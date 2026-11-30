# CHAPTER 3. IMPLEMENTATION AND TESTING OF THE SYSTEM

## 3.1. Software implementation

The prototype of the intelligent driver safety monitoring system was implemented in the Python 3.11 programming language using the tools listed in Table 14. The source code consists of about 2,000 lines and is organised as a package of reusable modules (`dms`) and several executable programs, each of which corresponds to one component of the architecture shown in Figure 2. The structure of the project is given in Table 16.

**Table 16. Structure of the software. Data was obtained by the author – A.K.**

| File | Architecture layer | Purpose |
|---|---|---|
| `dms/config.py` | — | All thresholds and parameters of the system (Sections 2.4, 2.5) in one place |
| `dms/vision/landmarks.py` | Edge | Wrapper of the MediaPipe Face Landmarker model |
| `dms/vision/metrics.py` | Edge | Calculation of EAR (1), MAR (2), head pose and eye image cropping |
| `dms/vision/eye_classifier.py` | Edge | Inference of the CNN eye state classifier |
| `dms/vision/pipeline.py` | Edge | Extraction of all features from a single frame |
| `dms/vision/tracker.py` | Edge | Calibration, fusion rule (3), temporal analysis: closure duration, PERCLOS, yawns, looking away |
| `dms/risk.py` | Edge | Risk assessment module: rules of Table 11, escalation, cooldown |
| `dms/local_alert.py` | Edge | Local sound warning (buzzer substitute) |
| `dms/mqtt.py` | Network | MQTT client with JSON messages and Last Will |
| `dms/storage.py` | Application | SQLite database (Table 13) |
| `vehicle_unit.py` | Edge | In-vehicle unit: camera → vision → risk → alerts, MQTT publishing |
| `sensor_simulator.py` | Perception | Simulator of the MAX30102, MQ-3, MPU-6050 and NEO-6M sensors |
| `server.py` | Application | Data logger and Telegram notification service |
| `web_server.py` | Application | Dashboard backend: REST API, live WebSocket stream (FastAPI) |
| `web/static/` | Application | Dashboard frontend: HTML, CSS, JavaScript (ECharts, Leaflet) |
| `train_eye_model.py` | AI | Training and evaluation of the CNN on the MRL Eye Dataset |
| `experiment.py`, `analyze_experiment.py` | — | Guided experiment and its analysis (Section 3.4) |
| `tests/test_logic.py` | — | Unit tests of the algorithms |

**Vision module.** The main loop of the in-vehicle unit (`vehicle_unit.py`) captures a frame from the camera, mirrors it and passes it to the feature extraction function. The function detects 478 facial landmarks with MediaPipe, computes EAR, MAR and head angles and, if the CNN model is available, crops both eyes and computes the probability that they are closed. The calculation of the Eye Aspect Ratio directly implements formula (1) (Figure 7).

![Figure 7. Calculation of the Eye Aspect Ratio. Data was obtained by the author – A.K.](figures/code_ear.png)

The features are passed to the `DriverStateTracker` class, which performs calibration during the first 5 seconds (formula 4) and then, for each frame, applies the fusion rule (3) (Figure 8).

![Figure 8. Implementation of the fusion rule. Data was obtained by the author – A.K.](figures/code_fusion.png)

The tracker keeps the time of the beginning of the current eye closure, mouth opening and head turn, a sliding 60-second history of eye states for PERCLOS and a list of recent yawns, and returns a `VisualState` object containing all indicators and the current visual state (`ALERT`, `EYES_CLOSED`, `YAWNING`, `LOOKING_AWAY`, `FACE_NOT_VISIBLE`). Eye closure is evaluated only when the head is turned towards the road, because when the head is strongly rotated the eye landmarks become unreliable.

**Optimisation of CNN inference.** In the first version, calling the Keras model directly for each frame took about 43 ms for a pair of eye images, which limited the frame rate to about 20 frames per second. The model call was then compiled into a static computation graph using `tf.function`. This reduced the inference time to **3.1 ms**, i.e. by a factor of about 14, without any change in the results.

**Risk assessment module.** The `RiskEngine` class implements the rules of Table 11. On each call it receives the latest visual state and the latest sensor message and builds a list of active conditions, each with a level, a type and a human-readable message, for example `(2, "MICROSLEEP", "Eyes closed for 3.4 s")`. The overall risk level is the maximum level of the active conditions, held for 5 s after the conditions disappear. The module also implements escalation: three warnings within 10 minutes raise the level to Danger (`REPEATED_WARNINGS`), and a Danger state lasting more than 10 s raises it to Emergency (`NO_REACTION`). A collision detected by the accelerometer is latched for 30 s. A new alert is generated when a condition becomes active (rising edge), but not more often than once every 60 s for the same type.

**Sensor simulator.** The `sensor_simulator.py` program models the vehicle and the driver and publishes a sensor message once per second in the format of Section 2.6. The vehicle moves along a closed route through the centre of Tashkent at a speed of 50–70 km/h, the GPS coordinates are calculated by interpolating between route points, and the accelerometer and other values include random noise and occasional hard braking events (about −0.5 g), which must not be mistaken for a crash. Five scenarios are supported (Table 17). The scenario can be switched at any moment from the dashboard via the MQTT topic `dms/{vehicle_id}/sim/control`.

**Table 17. Scenarios of the sensor simulator. Data was obtained by the author – A.K.**

| Scenario | Simulated behaviour | Expected reaction |
|---|---|---|
| `normal` | Heart rate ≈ 72 bpm, alcohol ≈ 0.02 mg/L, acceleration ≈ 1 g | No alerts |
| `fatigue` | Heart rate gradually decreases to 56 bpm | Supports visual drowsiness detection |
| `alcohol` | Alcohol concentration rises to 0.35 mg/L | Level 2 `ALCOHOL`, then Level 3 `NO_REACTION` |
| `cardiac` | Heart rate rises to 170 bpm | Level 1, then Level 3 `CRITICAL_HEART_RATE` |
| `crash` | Impact of about 6 g after 3 s, speed drops to 0 | Level 3 `CRASH` |

**Unit testing.** The correctness of the algorithms was verified with 17 automated unit tests (`tests/test_logic.py`) covering the EAR and MAR formulas, calibration, measurement of closure duration and PERCLOS, the fusion rule (3), bridging of short interruptions, closure with a lowered head, loss of the face during a head turn, yawn counting, all risk levels, the distinction between braking and a crash, the level hold, the cooldown period and both escalation rules. Five of these tests were added after the experiments described in Section 3.4.2. All tests pass.

## 3.2. Alert system

Alerts are generated at three levels, which corresponds to the multi-level scheme proposed in Section 2.5.

**Local warning.** The `LocalAlarm` class plays a short sound signal when a new Warning-level condition appears and a repeating signal every second while the risk level is Danger or Emergency. On the laptop the system sounds of macOS are used; on a Raspberry Pi the same class would control the buzzer through a GPIO output. In addition, the video window displays a coloured bar with the current risk level and the list of active reasons (Figure 9). The local warning does not depend on the network connection, which satisfies requirement NFR-4.

![Figure 9. Video window of the in-vehicle unit: facial landmarks, indicators and risk level. Data was obtained by the author – A.K.](figures/fig3_1_video.png)

**Remote notification.** Each new alert is published by the in-vehicle unit to the topic `dms/{vehicle_id}/alerts` with QoS 2. The server stores it in the `events` table and, if its level is 2 or higher, passes it to the notification service, which sends a message to the contact person via the Telegram Bot API. To avoid delaying the processing of MQTT messages, sending is performed in a separate thread through a queue. After successful delivery the `notified` field of the event is set to 1. An example of a message is shown in Figure 10.

![Figure 10. Example of a Telegram notification. Data was obtained by the author – A.K.](figures/code_telegram.png)

The link opens the location of the vehicle on a map on the recipient's phone. To connect a real Telegram account, it is enough to create a bot through @BotFather and set the `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` environment variables; without them the service works in a test mode in which the messages are written to the log.

## 3.3. Monitoring dashboard

The monitoring dashboard ("DriverGuard") is a single-page web application through which a fleet dispatcher or a relative of the driver follows the state of the vehicle in real time (Figure 11). It consists of a backend written with the FastAPI framework (`web_server.py`) and a frontend written in HTML, CSS and JavaScript without a build step (`web/static`).

**Backend.** At start-up the backend subscribes to all MQTT topics of the fleet (`dms/+/+`) and keeps the latest message of each type for every vehicle in memory. Every incoming message is immediately forwarded to all connected browsers over a **WebSocket** connection, so the page is updated as soon as data appears, without periodic reloading. In addition, the backend provides a small REST API (Table 18), through which the page loads the recent history when it is opened, the list of events and the statistics, and through which the operator controls the sensor simulator.

**Table 18. REST API of the dashboard backend. Data was obtained by the author – A.K.**

| Method and path | Purpose |
|---|---|
| `GET /api/config` | Thresholds of the risk engine, so that the charts show exactly the limits used for detection |
| `GET /api/vehicles` | List of vehicles |
| `GET /api/state/{id}` | Latest sensor, vision, risk and status messages of a vehicle |
| `GET /api/history/{id}?minutes=N` | Sensor readings, visual indicators, risk levels and route for the last N minutes |
| `GET /api/events/{id}` | Event history with notification status |
| `GET /api/stats/{id}?hours=N` | Number of alerts by level, number of notifications sent |
| `POST /api/simulator/{id}` | Switch the scenario of the sensor simulator |
| `WS /ws` | Live stream of all MQTT messages |

The delay of delivering a message from the MQTT broker to the browser through the backend was measured on 100 messages: the mean was 0.71 ms, the 95th percentile 0.91 ms and the maximum 1.07 ms (all components on the same computer). Thus the dashboard adds practically no delay to the reaction of the system.

**Frontend.** The page is divided into the following areas:

- a **top bar** with the vehicle selector, the vehicle status (online/offline, determined by the arrival of data from the in-vehicle unit in the last 5 s), the state of the live connection and a light/dark theme switch;
- the **risk level card** — the most prominent element of the page — showing the current level (0–3) with its name, an icon, the system response at this level, the active risk factors with their messages and the time spent in the current level; at levels 2 and 3 the card is highlighted with a pulsating border;
- the **driver state card** with the visual state (alert, eyes closed, yawning, looking away, face not visible), the calibration status and four meters — duration of eye closure, duration of looking away, PERCLOS and the number of yawns — on which the warning and danger thresholds are marked;
- the **vehicle card** with the speed, coordinates, current scenario and the number of alerts of each level and notifications sent in the last 24 hours;
- six **indicator tiles** (EAR, PERCLOS, heart rate, alcohol, speed, acceleration), each with the current value, a note about the relevant threshold and a sparkline for the last 90 s;
- **live telemetry**: five time-aligned charts (EAR, PERCLOS, heart rate, alcohol, acceleration) for the last 1, 5 or 15 minutes, with a shared crosshair and tooltips; the thresholds of the risk engine are drawn as labelled dashed lines;
- a **map** (Leaflet, OpenStreetMap) with the route and the current position of the vehicle, whose marker is coloured according to the risk level;
- the **event list** with filtering by level, and pop-up notifications that appear when a new alert arrives;
- the **simulator control panel** for switching the scenarios of the sensor simulator during demonstrations.

When designing the interface, the following principles of data visualisation were applied. The four risk levels are shown with a fixed status palette (green, yellow, orange, red) and are always accompanied by an icon and a text label, so that the meaning never depends on colour alone, which is important for colour-blind users. Each chart shows one quantity on one axis — no chart has two vertical scales — and the charts share a common time axis, so that, for example, a drop of EAR can be compared directly with the change of heart rate at the same moment. The telemetry has an equivalent table view. The dark theme uses its own colour steps chosen for a dark background rather than a simple inversion. The layout adapts to the screen width, so the dashboard can also be opened on a smartphone. All libraries (ECharts, Leaflet) are stored with the project, so the dashboard works without an Internet connection; only the map tiles require it.

![Figure 11. Monitoring dashboard during the crash scenario: risk level 3 (Emergency), sensor tiles, live telemetry and the vehicle's location. Data was obtained by the author – A.K.](figures/fig3_2_dashboard.png)

The whole prototype is started with a single script, `run_demo.sh`, which launches the MQTT broker, the server, the sensor simulator, the dashboard (http://localhost:8080) and the in-vehicle unit.

## 3.4. Experiments and results

### 3.4.1. Training and evaluation of the eye state classifier

The MRL Eye Dataset contains 84,898 infrared images of the eyes of 37 people. The data was split by subject, as described in Section 2.4, so that the test set contains only people whose images were never used for training (Table 19). Examples of images are shown in Figure 12.

**Table 19. Split of the MRL Eye Dataset. Data was obtained by the author – A.K.**

| Set | Subjects | Images | Open | Closed |
|---|---|---|---|---|
| Training | 25 | 66,449 | 30,547 | 35,902 |
| Validation | 5 | 10,523 | 9,091 | 1,432 |
| Test | 7 | 7,926 | 3,314 | 4,612 |
| **Total** | **37** | **84,898** | **42,952** | **41,946** |

![Figure 12. Examples of open (top) and closed (bottom) eye images from the MRL Eye Dataset (Fusek, 2018)](figures/fig3_3_mrl_samples.png)

The model was trained on the laptop's CPU (Apple M1 Pro) in two stages: 4 epochs with the frozen MobileNetV2 base (learning rate 10⁻³) and 4 epochs of fine-tuning the upper 40 layers (learning rate 10⁻⁴), with a batch size of 128. Training took 5 minutes 51 seconds. The model with the best validation accuracy was saved. The training curves are shown in Figure 13: during fine-tuning the validation accuracy increased from 93.8% to 96.2% (epoch 7), after which signs of overfitting appeared (epoch 8).

![Figure 13. Accuracy and loss during training; the dashed line separates the two stages. Diagram was built by the author – A.K.](figures/fig3_4_training_history.png)

To check whether stronger regularisation would improve the model, a second experiment was carried out with additional augmentation (random translation and Gaussian noise), dropout of 0.5, label smoothing of 0.1 and gentler fine-tuning (30 layers, learning rate 5·10⁻⁵, early stopping). Its best validation accuracy was lower — 92.6% compared with 96.2% — so, following the rule that the model is selected only by the validation set, the first (baseline) model was chosen. The test set was used only for the final evaluation.

The results of the selected model on the test set are given in Table 20, and the confusion matrix in Figure 14.

**Table 20. Results of the eye state classifier on the test set (7 unseen subjects, 7,926 images). Data was obtained by the author – A.K.**

| Metric | Value |
|---|---|
| Accuracy | 89.2% |
| Precision (closed) | 91.9% |
| Recall (closed) | 89.3% |
| F1-score (closed) | 90.6% |
| ROC AUC | 0.951 |
| Number of parameters | 411,489 |
| Model size | 4.7 MB |
| Inference time (two eyes, CPU) | 3.1 ms |

![Figure 14. Confusion matrix of the eye state classifier on the test set. Diagram was built by the author – A.K.](figures/fig3_5_confusion_matrix.png)

Out of 4,612 closed-eye images, 4,117 were classified correctly and 495 were missed; out of 3,314 open-eye images, 363 were mistakenly classified as closed. The accuracy of 89.2% is slightly below the target of 90% set in requirement NFR-3. The difference between the validation accuracy (96.2%) and the test accuracy (89.2%) shows that the quality of the classifier depends noticeably on the individual person — the shape of the eyes, glasses, reflections. This is exactly why in the proposed system the decision about eye closure is not made by the CNN alone, but by the fusion rule (3) together with the individually calibrated EAR threshold. The contribution of each component under real conditions is evaluated in Section 3.4.2.

It should also be noted that the MRL images were recorded with infrared cameras, while the prototype uses an ordinary colour webcam. Despite this difference in domain, the model gives correct predictions on webcam images: in a test session the probability of closure for open eyes was close to 0, and for closed eyes reached 0.999. On the target hardware with an infrared camera (Table 8), the input images will be closer to the training data.

### 3.4.2. Real-time experiment with a participant

**Methodology.** To evaluate the vision module under real conditions, a guided experiment was developed (`experiment.py`). The participant sits in front of the laptop camera as a driver would, and the program gives voice and on-screen instructions according to a fixed protocol, while recording every frame with the instruction active at that moment. This makes it possible to compare the reaction of the system with the known "ground truth" — what the participant was asked to do and when. The protocol consists of 41 steps (Table 21) and takes about 5 minutes.

**Table 21. Protocol of the experiment. Data was obtained by the author – A.K.**

| Stage | What the participant does | Repetitions | Expected reaction of the system |
|---|---|---|---|
| Setup | Turns to face the camera directly (|yaw| < 12°, |pitch| < 20° for 2 s) | 1 | — |
| Calibration | Looks at the camera with eyes open, 8 s | 1 | Individual EAR threshold (4) |
| Normal driving | Looks at the camera and blinks naturally, 60 s | 1 | No alerts |
| Short eye closure | Closes the eyes for 2.5 s until a sound signal | 5 | `EYES_CLOSED` (Warning) after 1.5 s |
| Long eye closure | Closes the eyes for 4.5 s until a sound signal | 5 | `MICROSLEEP` (Danger) after 3 s |
| Yawning | Yawns with the mouth wide open | 3 | Yawn detected after 1.5 s |
| Looking away | Turns the head left or right for 5 s | 6 | `DISTRACTION` (Warning) after 3 s |
| Rest | 6 s pause between trials, eyes open, looking at the camera | 19 | No alerts |

The recorded data is analysed by the `analyze_experiment.py` program, which calculates for each trial whether the expected condition was detected, the time from the actual onset of the behaviour (for example, the first frame in which the eyes are closed) to the alert, and the number of alerts raised during normal driving and rest periods, which are counted as false alarms. Since the raw features (EAR, MAR, head angles, CNN probability) of every frame are saved, the analysis program can also replay the recording offline with a different eye-closure rule — EAR only, CNN only, or the fusion rule (3) — and thus compare their contribution on exactly the same data.

**Pilot experiment.** A first (pilot) run of the experiment, carried out before the final version of the protocol, gave the following results: short eye closures were detected in 5 of 5 trials with an average time from closure to alert of 1.58 ± 0.15 s (threshold 1.5 s), but long closures were detected in only 2 of 5 trials, yawning in 0 of 3 trials and looking away in 4 of 6 trials, and 7 false `DISTRACTION` alerts were raised in 2.3 minutes of normal driving and rest. A frame-by-frame analysis of the recording revealed three reasons for these results:

1. *Inconsistent head position during calibration.* During calibration the participant's head was turned by about 31° relative to the camera (the participant looked at the screen rather than at the camera). When the participant later looked directly at the camera as instructed, the system interpreted this as a 31° head turn, which caused the false `DISTRACTION` alerts and interfered with the other tests. To prevent this, a **setup stage** was added to the protocol: the experiment does not start until the participant's face is turned directly towards the camera, and the video window is placed at the top of the screen directly under the camera.
2. *A weakness of the algorithm.* In one long closure trial the eyes were closed for the whole period (CNN probability 0.97), but the closure timer was restarted several times: by single frames in which the EAR briefly exceeded the threshold, and by frames in which the head position was classified as "looking away". Two improvements were made to the tracker. First, short interruptions of up to 0.2 s no longer end an eye-closure episode (0.3 s for looking away and mouth opening). Second, eye closure is now ignored only when the head is turned **sideways**, when the eye landmarks are really unreliable; a lowered head no longer cancels the closure, because closed eyes with the head dropping forward is exactly the picture of a driver falling asleep. Both changes are covered by new unit tests (15 tests in total).
3. *Insufficient behaviour of the participant.* In two long closure trials the eyes were actually closed for only 1.2–1.9 s, and in the yawning trials the mouth was barely opened (maximum MAR 0.01–0.78, with only 0.7 s above the threshold of 0.6). These are not errors of the system; the voice instructions were therefore made clearer ("keep your eyes closed until you hear the signal", "yawn widely").

At the same time, the pilot run confirmed the real-time performance of the system: the processing rate was 25.5 frames per second with a median processing time of 13.1 ms per frame (95th percentile 13.6 ms), and the face was detected in 99.6% of frames. During the minute of normal driving the participant blinked 15 times (15 blinks per minute, average duration about 300 ms), and none of these blinks caused an eye-closure alert, which shows that the 1.5 s threshold reliably separates normal blinks from dangerous eye closures.

**Main experiment.** After these changes the main experiment was carried out with the final protocol. The setup stage took 5.2 s, after which the calibration gave an individual EAR threshold of 0.194 and a residual head rotation of only −2.2° (yaw) and 2.3° (pitch), i.e. the participant was facing the camera. The experiment lasted 266 s, during which 6,807 frames were processed. The timeline of the experiment is shown in Figure 15, and the detection results in Table 22.

![Figure 15. Timeline of the main experiment: EAR with the individual threshold, CNN probability of closed eyes, MAR and head yaw, with the protocol stages (coloured areas) and active alerts (red line). Diagram was built by the author – A.K.](figures/fig3_6_experiment_timeline.png)

**Table 22. Results of the main experiment. Data was obtained by the author – A.K.**

| Test | Trials | Detected | Detection rate | Time from onset of the behaviour to alert, s | Threshold, s |
|---|---|---|---|---|---|
| Eye closure 2.5 s (warning) | 5 | 5 | 100% | 1.52 ± 0.02 | 1.5 |
| Eye closure 4.5 s (microsleep) | 5 | 5 | 100% | 3.01 ± 0.00 | 3.0 |
| Yawning | 3 | 2 | 67% | 1.51 ± 0.01 | 1.5 |
| Looking away 5 s (distraction) | 6 | 3 (5 after correction) | 50% (83%) | 2.99 ± 0.01 | 3.0 |

The time from the onset of the behaviour to the alert is measured from the first frame of the episode of closed eyes, open mouth or turned head that caused the alert. In all detected trials the alert was raised no later than 35 ms — i.e. within one video frame — after the threshold duration had elapsed. Therefore the delay introduced by the processing itself is negligible, and the total reaction time of the system is determined by the chosen thresholds, which satisfies requirement NFR-2 (≤ 0.5 s). The participant's own reaction time to the voice instructions, which is not included in these values, was 0.8–1.6 s for eye closure.

**All 10 eye-closure trials were detected**, both the short ones (Warning level) and the long ones (microsleep, Danger level), compared with 7 of 10 in the pilot experiment. In two trials the participant first closed the eyes briefly, opened them for 0.1–0.6 s and closed them again; the system correctly treated these as two separate episodes and raised the alert 1.5 s and 3.0 s after the beginning of the second, sustained closure.

The analysis of the trials that were not detected showed the following:

1. *Yawning, trial 3*: the mouth was open beyond the MAR threshold of 0.6 for only 0.66 s, which is shorter than the 1.5 s required for a yawn, so the absence of an alert is correct.
2. *Looking away, trial 1*: the participant turned the head 3.8 s after the instruction, and the head was turned for only 2.7 s before the end of the observation window, less than the 3 s threshold.
3. *Looking away, trials 4 and 6*: the head was turned so far (more than 75°) that the face was seen in profile and MediaPipe lost it in 32–49% of the frames. In the version of the tracker used during the experiment, the loss of the face interrupted the "looking away" timer, so the timer never reached 3 s. This is a real shortcoming of the algorithm: a driver who has turned so far that the face is no longer visible is even more distracted. The tracker was corrected: if the face is lost while the head is turned away, the look-away episode continues. Replaying the recorded data with the corrected algorithm gives 5 of 6 detected trials; the only remaining miss is trial 1, in which the participant did not perform the action for long enough.

**False alarms.** During the minute of normal driving the participant blinked 17 times (median blink duration 233 ms, maximum 501 ms); none of these blinks caused an eye-closure alert. However, the recorded data revealed one false *Drowsiness* warning lasting about 14 s (43.7–57.4 s), which also triggered the *Repeated warnings* escalation. The analysis showed two causes. First, the PERCLOS indicator was calculated from the eye state after bridging short interruptions (Section 3.4.2, pilot experiment, item 2); this bridging lengthened each blink by up to 0.2 s and raised PERCLOS from the real 9.9% to 16.5%, above the 15% threshold. By definition, PERCLOS must be calculated from the per-frame eye state, so the bridging was removed from its calculation. Second, when PERCLOS fluctuated around the threshold, each crossing was counted as a new warning, and three such crossings within a few seconds triggered the escalation. Now a new warning episode is counted only if no warning was active during the previous 5 s. With both corrections, which are covered by unit tests (17 tests in total), the maximum PERCLOS during normal driving in the recorded data is 9.3%, and no false alarms remain.

During the rest periods one *Microsleep* alert was registered (at 76–80 s). The data shows that after the sound signal of the first short-closure trial the participant kept the eyes closed for another 4.2 s (EAR 0.058, CNN probability 0.96); thus this alert reflects the real state of the eyes and is not a false alarm.

**Comparison of eye-closure rules.** Table 23 compares the three eye-closure rules on the recorded data.

**Table 23. Comparison of eye-closure rules (main experiment). Data was obtained by the author – A.K.**

| Rule | Closure trials detected | Frames classified as closed during closure trials* | Frames classified as closed during normal driving** |
|---|---|---|---|
| EAR only (individual threshold) | 10/10 | 99.2% | 7.5% |
| CNN only (P > 0.5) | 10/10 | 99.0% | 5.0% |
| Fusion rule (3) | 10/10 | 99.2% | 7.5% |

\* from 1.5 s after the instruction until the signal, when the eyes were certainly closed;
\** these frames correspond to normal blinks.

The EAR and CNN decisions coincided in 94.7% of all 6,672 frames with a detected face. Under good lighting and with an individually calibrated threshold, the EAR alone was sufficient for this participant, and the CNN, working independently, gave practically the same result. This is an important observation: although the CNN was trained only on infrared images of other people, it correctly recognises closed eyes in images from an ordinary webcam. The benefit of combining the two methods is expected in more difficult conditions — glasses, uneven lighting, narrow eyes — in which one of the methods becomes unreliable; this could not be verified in an experiment with one participant and should be the subject of further research.

**Performance.** The average processing rate was 25.6 frames per second, the average processing time per frame was 13.1 ms (95th percentile 13.5 ms), including face landmark detection, all indicators, the CNN and the risk assessment. This is 1.7 times higher than the requirement NFR-1 (15 frames per second); the actual frame rate is limited by the camera rather than by the computations. The face was detected in 98.0% of the frames; the missing frames correspond to the moments when the head was turned to a profile position.

**Limitations.** The experiment was carried out with one participant, indoors, in daylight, and the dangerous states were simulated deliberately rather than occurring naturally. Detection of real, gradually developing drowsiness, operation at night with an infrared camera and operation in a moving vehicle require further testing with a larger group of drivers. It should also be noted that two of the corrections described above were evaluated by replaying the data on which they were found; their effect should be confirmed in an independent experiment.

### 3.4.3. Testing of the IoT part and the alert system

The IoT part of the system was tested by running all components together — the Mosquitto broker, the server, the sensor simulator and the in-vehicle unit — and switching the scenarios of the simulator. The results are given in Table 24.

**Table 24. Results of scenario testing. Data was obtained by the author – A.K.**

| Scenario | Event | Time after switching the scenario | Level |
|---|---|---|---|
| Alcohol | `ALCOHOL` (0.17 mg/L) | 6.1 s | 2 — Danger |
| Alcohol (no reaction) | `NO_REACTION` | 16.2 s (10 s after Danger) | 3 — Emergency |
| Crash | `CRASH` (6.9 g) | 4.2 s (impact generated after 3 s) | 3 — Emergency |
| Heart problem | `ABNORMAL_HEART_RATE` (122 bpm) | 11.3 s | 1 — Warning |
| Heart problem | `CRITICAL_HEART_RATE` (155 bpm) | 17.4 s | 3 — Emergency |
| Face not visible while moving | `FACE_NOT_VISIBLE` | 5.1 s after the face disappeared | 2 — Danger |
| Normal driving with hard braking | — | — | 0 — no false crash alerts |

The moment of switching was recorded with an accuracy of 1 s. The times for the alcohol and heart scenarios are determined mainly by how quickly the simulated physiological values change; the detection itself happens on the first sensor message that exceeds the threshold, i.e. within the 1-second sensor period. The crash was detected on the first message after the impact. In all cases the system reacted with exactly the level defined in Table 11, the escalation rules worked, and hard braking events of about −0.5 g did not cause false crash alerts.

The delay of message delivery through the MQTT broker, measured as the difference between the time an alert was created in the in-vehicle unit and the time it was received by the server, was 19–30 ms (the broker and all components ran on the same computer). After receiving an alert of level 2 or 3, the server immediately formed a notification message with the time and a map link. Switching the scenario with the button of the dashboard led to the corresponding change of the risk level on the dashboard within a few seconds, which confirms that the full data path — dashboard → MQTT → simulator → in-vehicle unit → MQTT → server → database → dashboard — works correctly.

### 3.4.4. Summary of results

Table 25 compares the results with the requirements of Section 2.1.

**Table 25. Compliance with the requirements. Data was obtained by the author – A.K.**

| Requirement | Target | Result | Met |
|---|---|---|---|
| NFR-1 Performance | ≥ 15 frames/s | 25.6 frames/s | Yes |
| NFR-2 Response time | ≤ 0.5 s after the condition is met | ≤ 0.035 s | Yes |
| NFR-3 Accuracy of the eye state classifier | ≥ 90% | 89.2% on images of unseen people (MRL); 10/10 closure trials detected in real time | Partly |
| NFR-4 Autonomy | Local warning without network | Local alarm works without MQTT | Yes |
| NFR-5 Privacy | Video not transmitted | Only numerical data and events are transmitted | Yes |
| NFR-6 Low cost | Inexpensive hardware | ≈ 184 USD per vehicle | Yes |
| NFR-7 Adaptability | Individual calibration | Individual EAR threshold and head position | Yes |
| NFR-8 Extensibility | New sensors without changing the core | Publish/subscribe architecture | Yes |

## 3.5. Economic efficiency

The economic assessment compares the cost of equipping a vehicle with the proposed system with the potential losses it helps to prevent. Since the cost of road accidents and tariffs differ between regions, the calculation is made for a typical case — a small commercial fleet of 20 vehicles (taxi or delivery service) — with the assumptions stated explicitly, so that it can be repeated with other input data.

**Capital costs.** The cost of the hardware of one in-vehicle unit is about 184 USD (Table 8). Adding about 10 USD for installation, the capital cost per vehicle is about **194 USD**. The software is based entirely on free and open-source components (Python, OpenCV, MediaPipe, TensorFlow, Mosquitto, SQLite, FastAPI, ECharts, Leaflet) and the free Telegram Bot API, so no licence fees are required.

**Operating costs.** The volume of transmitted data was calculated from the actual size of the messages generated by the prototype (Table 26).

**Table 26. Data volume transmitted by one vehicle. Data was obtained by the author – A.K.**

| Message | Size with MQTT header, bytes | Frequency, Hz | Traffic, bytes/s |
|---|---|---|---|
| Sensor readings | 249 | 1 | 249 |
| Visual indicators | 365 | 2 | 730 |
| Risk level | 91 | 0.5 | 46 |
| Alerts | ≈ 200 | rare | ≈ 0 |
| **Total (without TCP/IP overhead)** | | | **≈ 1,025** |

Taking into account TCP/IP overhead (about 20%), one vehicle transmits about 1.2 KB/s, or about **4.4 MB per hour** of driving. With 8 hours of driving per day and 22 working days per month, this amounts to about 0.8 GB per month, which fits into an inexpensive mobile data package; the volume can be reduced by a factor of 3–4 by sending visual indicators only once per second or only when they change. Thanks to edge processing, video is not transmitted at all: transmitting even a low-quality video stream (≈ 500 kbit/s) would require about 225 MB per hour, i.e. about 50 times more.

With the assumptions in Table 27, the total annual cost of the system for one vehicle is about **107 USD**, and for a fleet of 20 vehicles about **2,130 USD**.

**Table 27. Annual cost of the system (fleet of 20 vehicles). Data was obtained by the author – A.K.**

| Item | Assumption | Per vehicle, USD/year | Fleet, USD/year |
|---|---|---|---|
| Hardware and installation | 194 USD, depreciation over 3 years | 64.7 | 1,293 |
| Mobile data | 3 USD/month | 36.0 | 720 |
| Server (virtual server for the whole fleet) | 10 USD/month | 6.0 | 120 |
| **Total** | | **106.7** | **2,133** |

**Effect.** The direct economic effect of the system is the reduction of losses from road accidents: damage to vehicles and cargo, medical costs, compensation, vehicle downtime and insurance payments, not to mention the main, non-monetary effect — saved lives and health. If the cost of one accident with damage is denoted by *C*, the system pays for itself when it prevents at least

$$N_{min} = \frac{2133}{C}$$

*Equation 5. Minimum number of prevented accidents for the system to pay for itself. Equation was derived by the author – A.K.*

accidents per year in the fleet. For example, if the average cost of an accident with injuries and vehicle damage is 5,000 USD, it is enough to prevent **one accident in two years** for the whole fleet of 20 vehicles. Given that drowsiness contributes to about 9.5% of all crashes (Owens et al., 2018) and distraction to a significant share of the rest, this condition is realistic for professional drivers who spend many hours a day behind the wheel. Additional benefits include faster arrival of help after a crash thanks to the automatic message with coordinates, objective data for fleet managers about drivers' fatigue, which can be used to plan working hours, and possible discounts on insurance.

Compared with factory-installed systems, which are available only in new vehicles, the proposed system can be installed in any existing vehicle, and compared with professional fleet systems, it does not require a subscription to a third-party monitoring service.

## 3.6. Discussion of the results

### 3.6.1. Verification of the hypothesis

The results of Section 3.4 make it possible to answer the research questions formulated in Section 1.5 according to the acceptance criteria of Table 15.

**RQ1 (eye state classifier).** The CNN reached an accuracy of 89.2%, an F1-score of 90.6% and a ROC AUC of 0.951 on seven people who were not used for training. Its inference time was 3.1 ms for both eyes. The accuracy criterion of 90% was met only partly: the result is 0.8 percentage points below it. However, in the real-time experiment the CNN alone detected all 10 eye-closure trials, and it agreed with the EAR indicator in 94.7% of the frames, although it had been trained on infrared images of other people. The answer to RQ1 is therefore positive with a qualification. The classifier is reliable enough to be used **together with** the calibrated EAR indicator, but not as the only source of the decision.

**RQ2 (real-time detection).** All 10 eye-closure trials were detected. The alert was raised within one video frame (no more than 35 ms) after the threshold duration. The system processed 25.6 frames per second. After the corrections described in Section 3.4.2, no false alarms remained in the recorded minute of normal driving with 17 natural blinks. Yawning and looking away were detected in all trials in which the participant performed the action for longer than the threshold. The answer to RQ2 is positive.

**RQ3 (IoT architecture).** In all scenarios the system reacted with exactly the level defined in Table 11, and hard braking did not cause false crash alerts. The delivery delay through the broker was 19–30 ms. One vehicle transmits about 1.2 KB/s, about 50 times less than a low-quality video stream (Section 3.5). The answer to RQ3 is positive.

Thus, the **working hypothesis is confirmed** for the conditions of the experiment. A system built from low-cost components and lightweight models detects the main dangerous states in real time, does not raise false alarms during normal driving and transmits only a small volume of data. The only quantitative criterion that was not fully met is the 90% accuracy of the CNN alone on unseen people. The fusion with the calibrated EAR indicator compensates for this.

### 3.6.2. Comparison with analogues

Table 28 compares the developed prototype with recent research prototypes (Section 1.5) and with commercial systems (Section 1.2). The comparison is qualitative. The accuracy values reported in different works were obtained on different data and with different splits, so they cannot be compared directly.

**Table 28. Comparison of the developed prototype with analogues. Data was obtained by the author – A.K.**

| Criterion | Research prototypes (Jahan et al., 2023; Florez et al., 2023; Safarov et al., 2023) | Commercial built-in and fleet systems | Developed prototype |
|---|---|---|---|
| Dangerous states detected | Eye closure; blinking and yawning | Drowsiness and distraction | Eye closure, PERCLOS, yawning, looking away, face not visible, alcohol, heart rate, crash |
| Sensors in addition to the camera | Not used | Vehicle sensors (built-in systems) | Heart rate, alcohol, accelerometer, GPS |
| Individual calibration | Not described | Not disclosed | Yes (EAR threshold and head position) |
| Evaluation on unseen people | Depends on the work | Not disclosed | Yes (subject-wise split) |
| Graded reaction and remote notification | Local warning | Local warning; video to a monitoring centre (fleet systems) | Four levels; Telegram message with GPS coordinates |
| Monitoring dashboard | Not described | Fleet systems only (subscription) | Yes (real-time web dashboard) |
| Can be installed in any vehicle | Yes (prototype) | No (built-in) / Yes (fleet, expensive) | Yes, about 184 USD |

The main difference of the developed system is not a higher accuracy of one component, but the **integration** of several components. It combines camera-based detection adapted to the individual driver, inexpensive IoT sensors, a graded reaction and remote notification in one low-cost system. This is the gap identified in Section 1.5.

### 3.6.3. Strengths and limitations

The **strengths** of the work are as follows:

- an integrated, working end-to-end system: camera, AI, sensors, MQTT, server, database, dashboard and notifications;
- a fair evaluation of the classifier on people who were not used for training;
- a repeatable experiment with a fixed protocol, recorded raw features and an analysis program;
- privacy by design: video never leaves the vehicle;
- low cost and the use of free and open-source software only;
- an architecture that allows the simulator to be replaced with real sensors without changing other components.

The **limitations** of the work, which also define the threats to the validity of the results, are as follows:

1. *Number of participants.* The real-time experiment was carried out with one participant. The results show that the method works, but they cannot be generalised to all drivers (external validity).
2. *Simulated states.* Drowsiness, yawning and looking away were performed on instruction and did not develop naturally. Natural drowsiness develops gradually and may look different.
3. *Laboratory conditions.* The experiment was carried out indoors, in daylight, with a laptop webcam and without vehicle vibration. Operation at night, with sunglasses and in a moving vehicle was not tested.
4. *Simulated sensors.* The IoT sensors were replaced by a software simulator. The algorithms were therefore tested on realistic but synthetic signals. The noise and failures of real MQ-3, MAX30102 and MPU-6050 sensors may require additional filtering.
5. *Replay of corrections.* Two corrections of the algorithm were evaluated by replaying the data on which the problems were found. Their effect should be confirmed in an independent experiment (internal validity).
6. *Domain of the training data.* The CNN was trained on infrared images, while the prototype uses a colour webcam. The agreement with EAR in the experiment is encouraging, but a larger evaluation on target-camera images is needed.
7. *Accuracy and latency on the edge device.* The processing time of 13.1 ms per frame and the CNN inference time of 3.1 ms were measured on a laptop (Apple M1 Pro). The Raspberry Pi 5 of the target configuration is slower, so a larger network would improve accuracy only at the cost of a lower frame rate. The trade-off between the width of MobileNetV2, model quantisation, the frame rate and the accuracy on the target device has not yet been measured.
8. *Cabin lighting and eyewear.* The experiment was carried out under uniform daylight and without glasses. Changing cabin lighting (night, oncoming headlights, sunlight through the windows), reflections on eyeglasses and sunglasses can make the eye landmarks and the eye image unreliable. The MRL Eye Dataset contains images with glasses, but the behaviour of the whole system under these conditions was not tested.

These limitations do not change the main conclusion, but they determine the directions of further work. The first direction is a benchmark on the Raspberry Pi 5 with real sensors and an infrared camera. It should measure the frame rate, the end-to-end latency, the processor load and temperature, and the accuracy for several variants of the classifier (different widths of MobileNetV2, 8-bit quantisation with TensorFlow Lite), so that the best balance between accuracy and latency can be chosen. The second direction is a test in difficult conditions: at night with infrared illumination, under changing cabin lighting and with eyeglasses and sunglasses. The third direction is an experiment with a group of drivers in a driving simulator or a real vehicle, and an evaluation on a dataset with natural drowsiness, such as UTA-RLDD (Ghoddoosian et al., 2019).

## 3.7. Conclusions on Chapter 3

1. A software prototype of the system was implemented in Python. It consists of an in-vehicle unit, a sensor simulator, a server with a database and a notification service, and a real-time web dashboard. Its algorithms are covered by 17 unit tests.
2. The CNN eye state classifier based on MobileNetV2 reached an accuracy of 89.2%, an F1-score of 90.6% and a ROC AUC of 0.951 on people not seen during training. Compiling the model reduced its inference time from 43 ms to 3.1 ms.
3. In the guided real-time experiment, all 10 eye-closure trials were detected within one video frame after the threshold duration, at 25.6 frames per second. After the corrections of the algorithm, no false alarms remained during normal driving.
4. Scenario testing confirmed the correct reaction of the multi-level risk model to alcohol, a crash, critical heart rate and the loss of the face, with a message delivery delay of 19–30 ms.
5. The working hypothesis was confirmed for the conditions of the experiment. The main limitations are the single participant, the simulated dangerous states and the simulated sensors.
6. For a fleet of 20 vehicles, the annual cost of the system is about 2,100 USD. The system pays for itself if it prevents one accident with a damage of 5,000 USD in two years.
