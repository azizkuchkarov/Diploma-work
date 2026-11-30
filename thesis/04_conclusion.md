# CONCLUSIONS

In this thesis, an intelligent safety monitoring system for drivers based on IoT and AI was designed, implemented as a prototype and tested experimentally. The main results are as follows.

1. The analysis showed that drowsiness, distraction, alcohol impairment and sudden health problems are among the most dangerous driver states and that all of them have measurable signs. Existing systems are built into expensive new vehicles or are costly fleet services, and most of them detect only one type of state. Research published in 2020–2024 mostly improves single components on image datasets. On this basis, the working hypothesis and three research questions were formulated.

2. A four-layer edge-based IoT architecture was developed. Video is processed in the vehicle, and only events and numerical data are sent via MQTT, about 4.4 MB per hour, roughly 50 times less than video. A target hardware configuration based on the Raspberry Pi 5 costs about 184 USD; in the prototype, the sensors were replaced by a simulator with the same message format.

3. A combined detection algorithm was developed. It computes EAR, PERCLOS, MAR and head pose from 478 MediaPipe landmarks and decides on eye closure with a fusion rule that combines an individually calibrated EAR threshold with a CNN.

4. A MobileNetV2-based CNN (411 thousand parameters) trained on the MRL Eye Dataset reached an accuracy of 89.2%, an F1-score of 90.6% and a ROC AUC of 0.951 on people not seen during training, with an inference time of 3.1 ms.

5. A four-level risk model (Normal, Warning, Danger, Emergency) was developed. Its reaction ranges from a local sound warning to a Telegram message with GPS coordinates. The complete prototype was implemented in Python and covered by 17 unit tests.

6. In the guided real-time experiment, all 10 eye-closure trials were detected within one video frame after the threshold duration, at 25.6 frames per second, and no false alarms remained during normal driving after the corrections of the algorithm. Scenario testing confirmed the correct reaction to alcohol, a crash and critical heart rate, with an MQTT delay of 19–30 ms.

7. The working hypothesis was confirmed for the conditions of the experiment. Only the accuracy of the CNN alone was slightly below the target of 90%, which is compensated by the fusion with the calibrated EAR. The main limitations are the single participant, the simulated dangerous states and sensors, and the absence of measurements on the target edge device.

8. For a fleet of 20 vehicles, the system costs about 2,100 USD per year and pays for itself if it prevents one accident with a damage of 5,000 USD in two years.

Thus, the aim of the work has been achieved and all objectives have been fulfilled.

**Directions for further work.** The prototype should be transferred to the Raspberry Pi with real sensors and an infrared camera, where the trade-off between accuracy and latency should be measured for several model variants, including quantised ones. The system should be tested in a moving vehicle, at night, under changing cabin lighting and with eyeglasses, and evaluated on naturally developing drowsiness with a group of drivers.
