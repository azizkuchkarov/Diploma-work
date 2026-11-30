# CHAPTER 2. DESIGN OF THE INTELLIGENT DRIVER SAFETY MONITORING SYSTEM

## 2.1. System requirements

Based on the analysis carried out in Chapter 1, the requirements for the intelligent driver safety monitoring system were formulated. They are divided into functional requirements, which describe what the system must do, and non-functional requirements, which describe the quality characteristics of the system.

**Table 6. Functional requirements for the system. Data was obtained by the author – A.K.**

| No. | Requirement |
|---|---|
| FR-1 | The system must capture video of the driver's face in real time and detect the face and facial landmarks in each frame. |
| FR-2 | The system must detect prolonged eye closure (microsleep), calculate the PERCLOS indicator and detect yawning. |
| FR-3 | The system must classify the eye state (open/closed) using a trained neural network. |
| FR-4 | The system must estimate the head position and detect when the driver is not looking at the road for a prolonged time (distraction) or when the face is not visible. |
| FR-5 | The system must collect data from IoT sensors: heart rate, alcohol concentration, acceleration and GPS location. |
| FR-6 | The system must combine the results of video analysis and sensor data and determine the current risk level of the driver. |
| FR-7 | The system must warn the driver locally (sound signal and on-screen message) when a dangerous state is detected. |
| FR-8 | In serious and emergency situations, the system must send a notification with the vehicle's GPS coordinates to a contact person (relative, fleet dispatcher or emergency service). |
| FR-9 | The system must transmit sensor data and events to a server via the MQTT protocol. |
| FR-10 | The system must store events in a database and display the current state, sensor readings and event history on a monitoring dashboard. |

**Table 7. Non-functional requirements for the system. Data was obtained by the author – A.K.**

| No. | Requirement |
|---|---|
| NFR-1 | Performance: video processing at no less than 15 frames per second on the target hardware. |
| NFR-2 | Response time: the local warning must be issued no later than 0.5 s after the detection condition is met. |
| NFR-3 | Accuracy: the eye state classifier must achieve an accuracy of at least 90% on the test set. |
| NFR-4 | Autonomy: detection and local warning must work without an Internet connection; remote functions are used when a connection is available. |
| NFR-5 | Privacy: video of the driver must be processed only on the in-vehicle device and must not be transmitted to the server; only events and numerical data are transmitted. |
| NFR-6 | Low cost: the system must be implementable on inexpensive, widely available hardware. |
| NFR-7 | Adaptability: detection thresholds must be adapted to the individual driver by means of a calibration procedure. |
| NFR-8 | Extensibility: it must be possible to add new sensors and new types of notification without changing the core of the system. |

## 2.2. System architecture

The system is designed according to the layered IoT architecture described in Section 1.3 and follows the edge computing principle: computationally intensive and privacy-sensitive processing is performed in the vehicle, while the server is responsible for storage, visualisation and remote notification. The overall architecture of the system is shown in Figure 2.

![Figure 2. Architecture of the intelligent driver safety monitoring system. Diagram was built by the author – A.K.](figures/fig2_1_architecture.png)

The system consists of the following layers and modules.

**1. Perception layer.** This layer includes the camera directed at the driver's face and the sensors described in Table 2: the MAX30102 heart rate sensor, the MQ-3 alcohol sensor, the MPU-6050 accelerometer/gyroscope and the NEO-6M GPS receiver, as well as the buzzer used as an actuator for local warnings.

**2. Edge layer (in-vehicle unit).** This is the central computing unit installed in the vehicle (a Raspberry Pi in the target hardware configuration; a laptop in the prototype). It runs four software modules:

1. **Vision module** — captures frames from the camera, detects facial landmarks, calculates EAR, MAR, PERCLOS and head pose angles, runs the CNN eye state classifier and determines the visual state of the driver (alert, eyes closed, yawning, distracted, face not visible).
2. **Sensor module** — reads data from the IoT sensors at a fixed interval (1 Hz) and detects threshold events: abnormal heart rate, alcohol detected, crash detected.
3. **Risk assessment module** — combines visual and sensor events and determines the current risk level of the driver according to the rules described in Section 2.5.
4. **Local alert module** — activates the buzzer and displays a warning on the screen. It is triggered directly in the vehicle, without waiting for a response from the server, which satisfies requirements NFR-2 and NFR-4.

**3. Network layer.** The in-vehicle unit publishes sensor readings, the visual state and risk events as MQTT messages. In the vehicle, the connection to the Internet is provided by a 4G modem or the driver's smartphone acting as a Wi-Fi hotspot. The lightweight MQTT protocol with QoS levels and persistent sessions ensures reliable delivery over unstable mobile connections.

**4. Application layer.** On the server side, the following components operate:

1. **MQTT broker** (Eclipse Mosquitto) — receives messages from vehicles and distributes them to subscribers.
2. **Data logger** — subscribes to all topics and stores readings and events in the database.
3. **Database** (SQLite in the prototype; PostgreSQL can be used for a fleet) — stores sensor readings, events and alert history.
4. **Notification service** — subscribes to alert topics and sends messages to contact persons via the Telegram Bot API.
5. **Monitoring dashboard** — a web application that displays the current risk level, the visual indicators, sensor readings in charts, the vehicle's location on a map and the event history.

**5. Users.** The driver receives local warnings; relatives or a fleet dispatcher receive Telegram notifications and can view the dashboard; in emergency situations, a message with coordinates is sent to the emergency contact.

The use of a publish/subscribe architecture makes the system loosely coupled: the vision module, sensor module, logger, dashboard and notification service do not call each other directly but only exchange messages through the broker. This makes it possible to add new components (for example, a new sensor or a mobile application) simply by subscribing them to the relevant topics, which satisfies requirement NFR-8.

## 2.3. Selection of hardware components

The target hardware configuration of the in-vehicle unit was chosen according to the criteria of sufficient computing power for real-time video analysis, low cost and availability. The components and their approximate cost are listed in Table 8.

**Table 8. Hardware components of the in-vehicle unit (target configuration). Data was obtained by the author – A.K.**

| Component | Model | Main characteristics | Approx. price, USD |
|---|---|---|---|
| Central unit | Raspberry Pi 5 (4 GB) | 4-core ARM Cortex-A76, 2.4 GHz, Wi-Fi, Bluetooth, 2 camera interfaces, 40 GPIO pins | 60 |
| Camera | Raspberry Pi Camera Module 3 NoIR + IR LED illuminator | 12 MP, without IR filter for night operation | 35 |
| Heart rate sensor | MAX30102 | Heart rate and SpO₂, I²C interface | 5 |
| Alcohol sensor | MQ-3 with ADC module (ADS1115) | Alcohol vapour concentration, analog output | 8 |
| Accelerometer / gyroscope | MPU-6050 | 3-axis accelerometer (±2…±16 g) and 3-axis gyroscope, I²C | 4 |
| GPS receiver | u-blox NEO-6M | Positioning accuracy ~2.5 m, UART | 10 |
| Connectivity | 4G USB modem (or smartphone hotspot) | Mobile Internet access | 25 |
| Actuator | Active buzzer 5 V + LED | Sound and light warning | 2 |
| Power supply | 12 V → 5 V/5 A car converter | Power from the vehicle's on-board network | 15 |
| Other | microSD card 32 GB, case, wires | — | 20 |
| **Total** | | | **≈ 184** |

The MAX30102 sensor can be placed on the steering wheel at the point where the driver's finger rests, or replaced by a wearable device (a fitness band or smart watch) connected via Bluetooth. The MQ-3 sensor is placed near the driver's seat, for example on the steering column. The MPU-6050 is rigidly fixed to the vehicle body so that it measures the vehicle's acceleration. The camera is mounted on the dashboard or near the rear-view mirror, facing the driver.

The connection diagram of the sensors to the Raspberry Pi is shown in Figure 3. The MAX30102, MPU-6050 and ADS1115 (to which the analog output of the MQ-3 is connected) share the I²C bus (GPIO 2 — SDA, GPIO 3 — SCL) and have different addresses. The GPS receiver is connected to the UART interface (GPIO 14 — TX, GPIO 15 — RX), and the buzzer is connected to a GPIO output through a transistor switch.

![Figure 3. Connection diagram of sensors to the Raspberry Pi. Diagram was built by the author – A.K.](figures/fig2_2_wiring.png)

**Prototype configuration.** Because the work was carried out without access to physical sensors, the prototype was implemented on a laptop (Apple MacBook Pro with an M1 Pro processor and 16 GB of RAM). The laptop's built-in camera plays the role of the in-vehicle camera, and the IoT sensors are replaced by a **software sensor simulator** that generates realistic data and publishes it via MQTT in exactly the same format as the real sensor module would. This approach is widely used in the development of IoT systems: since all components communicate only through MQTT messages, replacing the simulator with real sensors does not require any changes to the other parts of the system. The simulator supports scenarios (normal driving, increasing fatigue, alcohol, crash) that make it possible to test the system's reaction to situations that cannot be safely reproduced in reality.

## 2.4. Design of the AI module for driver state detection

The vision module processes each frame from the camera according to the algorithm shown in Figure 4.

![Figure 4. Flowchart of frame processing in the vision module. Diagram was built by the author – A.K.](figures/fig2_3_flowchart.png)

**Step 1. Frame capture and preprocessing.** A frame is captured from the camera at a resolution of 640×480 pixels and mirrored horizontally. The frame is converted from BGR to RGB colour space for MediaPipe.

**Step 2. Facial landmark detection.** The MediaPipe Face Landmarker model detects the face and returns 478 landmarks (468 face mesh points and 10 iris points) with normalised coordinates. If no face is detected for more than a set time, the state "face not visible" is set, which may mean that the driver has turned away or lowered their head.

**Step 3. Calculation of geometric indicators.** The landmarks of the MediaPipe face mesh listed in Table 9 are used.

**Table 9. MediaPipe landmarks used to calculate the indicators. Data was obtained by the author – A.K.**

| Indicator | Landmark indices |
|---|---|
| Left eye (p₁…p₆) | 362, 385, 387, 263, 373, 380 |
| Right eye (p₁…p₆) | 33, 160, 158, 133, 153, 144 |
| Mouth (top, bottom, left, right) | 13, 14, 78, 308 |
| Head pose (nose tip, chin, eye corners, mouth corners) | 1, 152, 33, 263, 61, 291 |

EAR is calculated for each eye using formula (1), and the average value of both eyes is used. MAR is calculated using formula (2). The head rotation angles (yaw and pitch) are estimated from six landmarks using the `solvePnP` function of OpenCV with a generic 3D face model and an approximate camera matrix whose focal length is assumed to be equal to the frame width.

**Step 4. Eye state classification with a CNN.** Regions containing the eyes are cut out of the frame using the bounding boxes of the eye landmarks (with a margin), converted to grayscale and resized to the input size of the network. The CNN returns the probability that the eye is closed; the average probability for both eyes is used.

**Step 5. Fusion of eye state indicators.** An eye is considered closed in the current frame if

$$closed = \big(EAR < T_{EAR}\big) \;\lor\; \big(P_{CNN}(closed) > 0.5 \;\land\; EAR < 1.2\,T_{EAR}\big)$$

*Equation 3. Fusion rule for the decision about eye closure. Equation was derived by the author – A.K.*

that is, either the geometric indicator unambiguously shows closure, or the neural network detects closure and the geometric indicator is close to the threshold. This rule reduces both false alarms from the CNN (for example, when the eye region is cropped inaccurately) and missed closures from EAR (for example, with narrow eyes, when the open-eye EAR is low).

**Step 6. Temporal analysis.** The following quantities are maintained over time:

1. the duration of continuous eye closure, *t_closed*; closure longer than 1.5 s is classified as **microsleep warning**, longer than 3 s — as **microsleep danger**.
2. **PERCLOS** — the proportion of closed-eye frames in a sliding window of the last 60 s; values above 0.15 indicate drowsiness and above 0.30 indicate severe drowsiness.
3. the number of **yawns** in the last 5 minutes; a yawn is registered when MAR exceeds the threshold for at least 1.5 s; three or more yawns indicate fatigue.
4. the duration of **looking away** from the road (|yaw| > 30° or |pitch| > 20°); more than 3 s is classified as distraction. If the face is lost while the head is turned away (profile view), the look-away episode continues.

To make the duration measurements robust to noise, an episode of closed eyes is not interrupted by short gaps of up to 0.2 s in which the eyes appear open for one or a few frames (0.3 s for looking away and mouth opening); PERCLOS, by its definition, is calculated from the per-frame eye state without this bridging. Eye closure is not evaluated when the head is turned sideways (|yaw| > 30°), because the eye landmarks are unreliable in a profile view, but it is evaluated when the head is lowered, since closed eyes with the head dropping forward are a typical picture of a driver falling asleep.

**Individual calibration.** To satisfy requirement NFR-7, the system performs calibration during the first 5 seconds of operation, while the driver looks at the road with eyes open. The median EAR value during this time, *EAR₀*, is taken as the individual open-eye level, and the threshold is set as

$$T_{EAR} = \max\big(0.15,\; 0.7 \cdot EAR_0\big).$$

*Equation 4. Individual EAR threshold obtained during calibration. Equation was derived by the author – A.K.*

The baseline head angles measured during calibration are subtracted from subsequent measurements, so that the position of the camera relative to the driver does not affect the detection of looking away.

**Architecture of the CNN eye state classifier.** For eye state classification, a transfer learning approach based on MobileNetV2 (Sandler et al., 2018) was chosen. The architecture is shown in Table 10.

**Table 10. Architecture of the eye state classifier. Data was obtained by the author – A.K.**

| Layer | Output size | Description |
|---|---|---|
| Input | 96 × 96 × 3 | Grayscale eye image repeated in three channels |
| Data augmentation | 96 × 96 × 3 | Random brightness/contrast changes, rotation, zoom (training only) |
| MobileNetV2 (α = 0.35) base, pre-trained on ImageNet | 3 × 3 × 1280 | Feature extractor |
| Global average pooling | 1280 | Reduction of spatial dimensions |
| Dropout (0.3) | 1280 | Regularisation |
| Dense, sigmoid | 1 | Probability of the "closed" class |

The width multiplier α = 0.35 reduces the size of the network to approximately 0.4 million parameters in the base, which ensures fast inference on a CPU. Training is carried out in two stages: first, only the new classification layers are trained with the base frozen; then the upper layers of the base are unfrozen and the whole network is fine-tuned with a low learning rate. The binary cross-entropy loss function and the Adam optimiser are used.

**Dataset.** The model is trained on the MRL Eye Dataset (Fusek, 2018), which contains infrared images of open and closed eyes of 37 people, recorded with different sensors and under different lighting conditions, with and without glasses. Since several images of the same person are very similar, the dataset is split into training, validation and test sets **by subject** (different people in each set), so that the evaluation shows how the model works for people it has never seen.

## 2.5. Risk assessment and alert logic

The risk assessment module combines events from the vision module and the sensor module and determines one of four risk levels. The rules are given in Table 11.

**Table 11. Risk levels and system responses. Data was obtained by the author – A.K.**

| Level | Name | Conditions (any of) | System response |
|---|---|---|---|
| 0 | Normal | No dangerous signs | Monitoring continues |
| 1 | Warning | Eyes closed > 1.5 s; PERCLOS > 0.15; ≥ 3 yawns in 5 min; looking away > 3 s; heart rate < 50 or > 120 bpm | Short sound signal, warning on the screen, event logged |
| 2 | Danger | Eyes closed > 3 s; PERCLOS > 0.30; face not visible > 5 s while moving; alcohol above threshold; Level 1 repeated 3 times within 10 min | Continuous sound signal, recommendation to stop, Telegram notification to contact person |
| 3 | Emergency | Crash detected (acceleration > 4 g); heart rate < 40 or > 150 bpm; Level 2 state lasting more than 10 s without reaction | Telegram message with GPS coordinates and a map link to the emergency contact; continuous alarm |

The threshold for crash detection (4 g) is taken from studies of smartphone-based automatic accident detection systems, where it was shown to separate crashes from normal driving events such as hard braking and potholes (White et al., 2011). The alcohol threshold is a configurable parameter that should be set in accordance with national legislation and the calibration of the specific MQ-3 sensor.

To avoid repeated notifications, a **cooldown** period is applied: a remote notification of the same type is not sent again within 60 seconds. The level is reduced back to 0 when none of the conditions has been met for 5 seconds.

## 2.6. Data transmission and storage

**MQTT topic structure.** Each vehicle is identified by a unique identifier `{vehicle_id}`. The topic hierarchy is shown in Table 12.

**Table 12. MQTT topics. Data was obtained by the author – A.K.**

| Topic | Publisher | Frequency | QoS | Content |
|---|---|---|---|---|
| `dms/{vehicle_id}/sensors` | Sensor module | 1 Hz | 0 | Heart rate, alcohol, acceleration, GPS |
| `dms/{vehicle_id}/vision` | Vision module | 2 Hz | 0 | EAR, MAR, PERCLOS, head angles, visual state |
| `dms/{vehicle_id}/risk` | Risk assessment module | On change | 1 | Risk level and reasons |
| `dms/{vehicle_id}/alerts` | Risk assessment module | On event | 2 | Alert messages for notification |
| `dms/{vehicle_id}/status` | In-vehicle unit | On connect / Last Will | 1 | `online` / `offline` |

QoS 0 is used for frequent telemetry, where the loss of a single message is not critical, while QoS 1 and 2 are used for risk changes and alerts, whose delivery must be guaranteed. The status topic uses the MQTT Last Will and Testament mechanism: if the in-vehicle unit loses its connection unexpectedly, the broker automatically publishes `offline`, so the dispatcher sees that the vehicle is no longer being monitored.

**Message format.** Messages are encoded in JSON. An example of a sensor message is shown in Figure 5.

![Figure 5. Example of a sensor message. Data was obtained by the author – A.K.](figures/code_sensor_message.png)

An example of an alert message is shown in Figure 6.

![Figure 6. Example of an alert message. Data was obtained by the author – A.K.](figures/code_alert_message.png)

**Database.** The data logger stores data in a relational database. Its structure is shown in Table 13.

**Table 13. Database structure. Data was obtained by the author – A.K.**

| Table | Fields | Purpose |
|---|---|---|
| `sensor_readings` | id, ts, vehicle_id, heart_rate, alcohol, accel_x, accel_y, accel_z, lat, lon, speed, scenario | Sensor telemetry history |
| `vision_readings` | id, ts, vehicle_id, ear, mar, perclos, yaw, pitch, p_closed, state | Visual indicator history |
| `risk_changes` | id, ts, vehicle_id, level, reasons | History of the driver's risk level and its reasons |
| `events` | id, ts, vehicle_id, level, type, message, lat, lon, notified | Dangerous events and notification status |

## 2.7. Selection of software tools

The software tools used to implement the system are listed in Table 14.

**Table 14. Software tools. Data was obtained by the author – A.K.**

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.11 | Main programming language |
| OpenCV | 5.0 | Camera capture, image processing, head pose estimation |
| MediaPipe | 1.1 | Face and facial landmark detection |
| TensorFlow / Keras | 2.21 | Training and running the CNN eye state classifier |
| NumPy, pandas | — | Numerical computations and data processing |
| Eclipse Mosquitto | 2.x | MQTT broker |
| paho-mqtt | 2.x | MQTT client library for Python |
| SQLite | 3 | Database |
| FastAPI, Uvicorn | 0.143, 0.54 | Dashboard backend: REST API and WebSocket |
| ECharts, Leaflet | 5.5, 1.9 | Dashboard charts and map |
| Telegram Bot API | — | Sending notifications to contact persons |
| scikit-learn, Matplotlib | — | Model evaluation metrics and plots |

Python was chosen because it has the most complete ecosystem of libraries for computer vision, machine learning and IoT, and because the same code can run both on a laptop and on a Raspberry Pi.

## 2.8. Research methodology

The work follows the **design science** methodology for information systems and software engineering (Wieringa, 2014). In this methodology, a researcher designs an artefact to improve a problem context and then validates it empirically. Here the problem context is the monitoring of the driver's state (Section 1.5), and the artefact is the system designed in Sections 2.1–2.7. The design cycle consists of the investigation of the problem (Chapter 1), the design of the artefact (this chapter), and its implementation and validation (Chapter 3). Wieringa's book is older than ten years, but it is still the standard reference for this methodology and is included in the required readings of the course.

The validation uses the empirical methods of software engineering described by Felderer and Travassos (2020). Each research question is tested by a separate method, as shown in Table 15.

**Table 15. Methods for testing the research questions. Data was obtained by the author – A.K.**

| Question | Method | Data | Metrics | Acceptance criterion |
|---|---|---|---|---|
| RQ1 | Controlled offline experiment: training and evaluation of the CNN | MRL Eye Dataset split by subject (unseen people in the test set) | Accuracy, precision, recall, F1-score, ROC AUC, inference time | Accuracy ≥ 90% (NFR-3); inference fast enough for NFR-1 |
| RQ2 | Guided real-time experiment with a fixed protocol and known ground truth; offline replay with different eye-closure rules | Recording of every frame with the active instruction | Detection rate, time from the onset of the behaviour to the alert, false alarms, frames per second | All eye-closure trials detected; alert ≤ 0.5 s after the threshold (NFR-2); no false alarms in normal driving; ≥ 15 frames/s (NFR-1) |
| RQ3 | Scenario testing of the integrated system with the sensor simulator; measurement of message sizes | MQTT messages, server database | Correct risk level, reaction time, delivery delay, traffic per vehicle | Level as in Table 11 for every scenario; no false crash alerts; traffic ≪ video |

The experiments are designed so that their results can be checked and repeated. The dataset split is stored in a file and fixed by a random seed. The guided experiment is run by a program that gives the same instructions to every participant and stores the raw features of every frame. The analysis of the results is also performed by a program (Section 3.4.2). Unit tests check the algorithms independently of the experiments. The hypothesis is considered confirmed if the acceptance criteria of all three research questions are met. If a criterion is met only partly, this is stated explicitly, and the reasons are analysed in Section 3.6.

## 2.9. Conclusions on Chapter 2

1. Functional and non-functional requirements for the intelligent driver safety monitoring system were defined, including requirements for real-time performance, autonomy, privacy and low cost.
2. A four-layer architecture of the system was developed based on the IoT model and the edge computing principle: video is processed in the vehicle, and only events and numerical data are transmitted to the server via MQTT.
3. Hardware components for the target configuration based on the Raspberry Pi 5 were selected, with a total cost of about 184 USD. For the prototype, a laptop and a software sensor simulator are used, which are interchangeable with real hardware thanks to the message-based architecture.
4. An algorithm for detecting the driver's state was designed, combining geometric indicators (EAR, MAR, PERCLOS, head pose), a MobileNetV2-based CNN classifier of the eye state and individual calibration of thresholds.
5. A four-level risk assessment scheme was developed that combines visual and sensor data and determines the system's response, from a local warning to an emergency message with GPS coordinates.
6. The MQTT topic structure, message formats and database structure were designed.
7. The research methodology was defined: the work follows the design science approach, and each research question is tested by a separate empirical method with measurable acceptance criteria.
