# CHAPTER 1. ANALYSIS OF DRIVER SAFETY MONITORING SYSTEMS

## 1.1. Causes of road accidents related to the driver's condition

A road traffic accident is the result of an interaction between three groups of factors: the vehicle, the road environment and the human being. Numerous studies show that the human factor is by far the most significant of them. A large-scale crash causation survey conducted by the U.S. National Highway Traffic Safety Administration (NHTSA) found that the critical reason for the crash — the last event in the chain of events leading to it — was attributed to the driver in about 94% of the investigated cases, while vehicle failures and environmental conditions each accounted for only about 2% [5]. Among driver-related reasons, recognition errors (inattention, distraction, inadequate surveillance) and decision errors (driving too fast, misjudging gaps) were the most common.

The dangerous states of the driver that are relevant to this work can be divided into four groups.

**1. Fatigue and drowsiness.** Fatigue is a gradual decline in physical and mental performance caused by prolonged activity, lack of sleep or disruption of circadian rhythms. Two types of driver fatigue are distinguished: *sleep-related fatigue*, caused by sleep deprivation, night driving and sleep disorders (for example, obstructive sleep apnoea), and *task-related fatigue*, caused by the driving task itself — long monotonous journeys on highways, or, conversely, very intensive driving in heavy traffic. The most dangerous manifestation of fatigue is the *microsleep* — a short episode of sleep lasting from a fraction of a second to several seconds, during which the driver does not perceive the road and does not control the vehicle. Microsleeps often occur with the eyes partially or fully closed, and the driver may not remember them afterwards.

Drowsiness develops gradually and has characteristic external signs that can be observed on the driver's face:

- an increase in blink frequency and duration, followed by slow eyelid closure;
- a growing proportion of time during which the eyes are closed;
- frequent yawning;
- nodding of the head, inability to keep the head upright;
- a fixed, "glassy" gaze and reduced eye movement.

In addition, drowsiness is reflected in driving behaviour (unstable lane keeping, irregular steering corrections, fluctuations in speed) and in physiological indicators (decreased heart rate, changes in heart rate variability, changes in brain activity).

According to an estimate based on naturalistic driving data — continuous video recordings of the behaviour of thousands of drivers in real traffic — drowsiness was present in about 9.5% of all crashes and in about 10.6–10.8% of crashes involving significant property damage, injury or death [2]. These figures are several times higher than those obtained from police reports, since drowsiness is rarely recorded as the cause of an accident: it leaves no physical evidence, and drivers are reluctant to admit it.

**2. Distraction.** Distraction is the diversion of the driver's attention away from the activities critical for safe driving toward a competing activity. Visual distraction (eyes off the road), manual distraction (hands off the wheel) and cognitive distraction (mind off driving) are distinguished. Using a mobile phone combines all three types. The World Health Organization reports that drivers using a mobile phone are approximately four times more likely to be involved in a crash than drivers who do not use one [6]. Other common sources of distraction are eating and drinking, operating the multimedia system, talking to passengers and reaching for objects in the vehicle.

**3. Alcohol and drug impairment.** Alcohol slows reaction time, impairs coordination and judgement, narrows the field of view and increases the tendency to take risks. The risk of a crash increases significantly even at low blood alcohol concentrations and rises sharply as the concentration increases. Alcohol also intensifies drowsiness.

**4. Sudden deterioration of health.** A heart attack, stroke, epileptic seizure, hypoglycaemia or loss of consciousness while driving can lead to a crash even with a fully alert and sober driver. In such cases, it is critically important not only to stop the vehicle safely but also to call for medical help as soon as possible.

Analysis of these groups leads to an important conclusion: **most dangerous states of the driver have measurable external or physiological signs**. Eye closure, yawning and head position can be observed with a camera; heart rate can be measured with a pulse sensor; alcohol vapour can be detected with a gas sensor; a crash can be detected with an accelerometer. This makes it possible to build an automatic monitoring system that detects the dangerous state at an early stage and reacts before an accident happens — or, if an accident has already happened, immediately notifies those who can help.

## 1.2. Review of existing driver monitoring systems

Methods for detecting the driver's dangerous state are usually divided into three groups according to the source of information [7].

**Vehicle-based methods** analyse the parameters of vehicle motion: the steering wheel angle and its rate of change, the lateral position of the vehicle within the lane, speed and pedal use. A drowsy driver makes fewer small steering corrections and then sudden large ones, and the vehicle drifts within the lane. The advantage of these methods is that they are non-intrusive and use sensors already present in modern vehicles. Their disadvantages are that they detect drowsiness relatively late, depend strongly on road geometry, road quality and individual driving style, and work poorly at low speeds and in city traffic.

**Physiological methods** measure signals of the human body: the electroencephalogram (EEG), electrocardiogram (ECG) and heart rate variability, electrooculogram (EOG), skin conductance and others. EEG is considered one of the most accurate indicators of the transition from wakefulness to sleep. However, most of these methods require electrodes attached to the driver's body, which is uncomfortable and unacceptable for everyday use. Contactless or wearable versions (sensors in the steering wheel or seat, smart watches and fitness bands) are less accurate, but are actively developing.

**Behavioural (vision-based) methods** use a camera directed at the driver and analyse the eyes, mouth, head position and gaze direction using computer vision. They are non-intrusive, detect drowsiness at an early stage and can also detect distraction (looking away from the road, using a phone). Their main difficulties are variable lighting, especially at night (solved by using infrared illumination and infrared cameras), sunglasses, and differences in the appearance of different people. Thanks to advances in deep learning, vision-based methods have become the dominant approach in modern driver monitoring systems.

Several **commercial systems** have been developed by automobile manufacturers and technology companies:

- **Volvo Driver Alert Control** (introduced in 2007) uses a forward-facing camera to monitor the vehicle's position relative to lane markings and warns the driver when the driving becomes uneven.
- **Mercedes-Benz Attention Assist** (introduced in 2009) builds an individual profile of the driver's steering behaviour during the first minutes of a trip and then detects deviations from this profile typical of fatigue; when fatigue is detected, a coffee-cup symbol and an audible warning recommend a break.
- **Bosch Driver Drowsiness Detection** uses data from the electric power steering angle sensor to detect characteristic steering patterns of a tired driver.
- **Subaru DriverFocus** uses an infrared camera on the dashboard to recognise the driver's face and detect signs of fatigue and distraction.
- **General Motors Super Cruise** and other partially automated driving systems use an infrared driver-facing camera to make sure that the driver keeps watching the road while the system steers the vehicle.
- **Seeing Machines Guardian** is an aftermarket system for commercial fleets that uses a camera to detect microsleeps and distraction, alerts the driver with sound and seat vibration, and sends video clips of dangerous events to a 24/7 monitoring centre.

The importance of such systems is recognised at the regulatory level. The European Union's General Safety Regulation (EU) 2019/2144 made the *Driver Drowsiness and Attention Warning* (DDAW) system mandatory for new vehicle types from July 2022 and for all new vehicles from July 2024, and the *Advanced Driver Distraction Warning* (ADDW) system mandatory for new types from July 2024 and for all new vehicles from July 2026 [8]. The European New Car Assessment Programme (Euro NCAP) also awards points for driver monitoring in its safety ratings.

**Research systems.** In the scientific literature, a large number of prototype systems have been proposed that combine low-cost hardware (Raspberry Pi, Arduino, ESP32) with computer vision algorithms. Typical prototypes detect eye closure using the Eye Aspect Ratio [3], activate a buzzer when drowsiness is detected, and, in IoT-oriented works, send a notification via GSM or the Internet. Some works add an alcohol sensor or an accelerometer for crash detection.

Table 1.1 compares the main approaches.

**Table 1.1. Comparison of existing driver monitoring approaches**

| Criterion | Vehicle-based (Volvo, Mercedes, Bosch) | Physiological (EEG/ECG) | Camera-based commercial (Subaru, Seeing Machines) | Proposed system |
|---|---|---|---|---|
| Drowsiness detection | Yes (late stage) | Yes (high accuracy) | Yes | Yes |
| Distraction detection | No | No | Yes | Yes |
| Alcohol detection | No | No | No | Yes (sensor) |
| Crash detection and emergency call | Separate system | No | Partly | Yes |
| Heart rate monitoring | No | Yes | No | Yes |
| Remote notification (IoT) | No | No | Fleet systems only | Yes |
| Intrusiveness | None | High | None | Low |
| Works in any vehicle | No (built-in) | Yes | Fleet systems only | Yes |
| Cost | Included in expensive cars | High | High | Low |

The analysis shows that existing solutions have the following **drawbacks**:

1. built-in systems are available only in new, mostly expensive vehicles and cannot be installed in the existing vehicle fleet;
2. most systems detect only one type of dangerous state (only drowsiness or only distraction) and do not consider alcohol impairment or health problems;
3. most consumer systems only warn the driver and do not notify relatives or emergency services, although in critical situations this can save a life;
4. professional fleet systems are expensive and require a subscription to a monitoring service.

These drawbacks justify the development of a low-cost universal system that combines several sources of information and uses IoT technologies for remote notification, which is the subject of this thesis.

## 1.3. Internet of Things technologies in transport

The **Internet of Things (IoT)** is a network of physical objects ("things") equipped with sensors, actuators, processing units and communication modules, which collect and exchange data over the Internet with minimal human involvement. The International Telecommunication Union defines IoT as a global infrastructure for the information society that enables advanced services by interconnecting physical and virtual things based on existing and evolving interoperable information and communication technologies [9].

The architecture of IoT systems is most often described as consisting of three layers [10]:

1. **Perception (sensing) layer** — sensors and actuators that collect information about the physical world (temperature, motion, images, location) and act on it (sound signals, lights, motors).
2. **Network (transport) layer** — communication technologies and protocols that transmit data from devices to processing systems: Wi-Fi, Bluetooth, cellular networks (GSM, 4G/LTE, 5G), LoRaWAN and others, together with gateways.
3. **Application layer** — servers, cloud platforms, databases and user applications that store, process and visualise data and provide services to users.

Extended architectures add a **processing (middleware) layer** between the network and application layers and a **business layer** on top. An important modern trend is **edge computing**: part of the data processing is performed directly on the device or near it, rather than in the cloud. For a driver monitoring system, edge computing is essential: the video stream from the camera cannot be continuously sent to the cloud because of bandwidth limits, unstable mobile coverage on highways and privacy concerns, while the reaction to a microsleep must take place within a fraction of a second. Therefore, video analysis is performed locally, and only compact results (events, sensor readings, coordinates) are sent to the server.

In transport, IoT is used in fleet management and vehicle tracking, remote diagnostics, usage-based insurance, smart parking, intelligent traffic lights, automatic emergency call systems (such as the European eCall system, mandatory in new cars in the EU since 2018) and driver monitoring.

**Sensors.** Table 1.2 lists the sensors relevant to a driver monitoring system.

**Table 1.2. Sensors for the driver monitoring system**

| Sensor | Example module | Measured parameter | Purpose in the system |
|---|---|---|---|
| Camera | USB/CSI camera, IR camera | Video of the driver's face | Detection of drowsiness and distraction |
| Pulse sensor | MAX30102 | Heart rate, blood oxygen saturation (SpO₂) | Detection of abnormal heart rate, fatigue indicators |
| Gas (alcohol) sensor | MQ-3 | Concentration of alcohol vapour in the air | Detection of alcohol impairment |
| Accelerometer / gyroscope | MPU-6050 | Linear acceleration and angular velocity on three axes | Detection of crashes, sharp braking and rollover |
| GPS receiver | NEO-6M | Latitude, longitude, speed, time | Location of the vehicle for emergency messages |
| Buzzer, LED | Active buzzer | — (actuator) | Local warning of the driver |

**Controllers.** Three classes of devices are commonly used in IoT prototypes:

- **Arduino** (for example, Arduino Uno based on the ATmega328P microcontroller) — a simple and inexpensive platform for reading sensors and controlling actuators, but too weak for image processing and without built-in network connectivity.
- **ESP32** — a low-cost microcontroller with integrated Wi-Fi and Bluetooth, well suited for collecting sensor data and sending it to the network, but not powerful enough for real-time deep learning on video.
- **Raspberry Pi** (4 or 5) — a single-board computer running Linux, with a quad-core ARM processor, a camera interface, USB, Wi-Fi and GPIO pins. It can run Python, OpenCV and lightweight neural networks in real time, which makes it the most suitable choice for the central unit of a driver monitoring system.

**Communication technologies.** Inside the vehicle, sensors are connected to the controller via wired interfaces (I²C, UART, GPIO) or Bluetooth. For communication with the server, the vehicle must use a cellular network (a GSM/4G modem or a smartphone hotspot), since Wi-Fi is available only in parking areas.

**Application-level protocols.** The most widely used IoT messaging protocols are:

- **HTTP/REST** — a universal request–response protocol of the web. It is simple and widely supported, but has a large header overhead and is not designed for continuous streams of small messages from many devices.
- **MQTT (Message Queuing Telemetry Transport)** — a lightweight publish/subscribe messaging protocol standardised by OASIS [11]. Devices (*publishers*) send messages to named *topics* on a central server called a *broker*, and any interested clients (*subscribers*) receive all messages from the topics they have subscribed to. Publishers and subscribers do not need to know about each other. MQTT has a minimal header of only 2 bytes, works over TCP, supports three levels of delivery guarantee (QoS 0 — at most once, QoS 1 — at least once, QoS 2 — exactly once), keeps a persistent connection and supports "last will" messages that notify subscribers when a device disconnects unexpectedly. These features make MQTT well suited for vehicles with unstable mobile connectivity.
- **CoAP (Constrained Application Protocol)** — a lightweight REST-like protocol over UDP designed for very constrained devices.

**Cloud and server platforms.** Collected data can be stored and visualised using IoT platforms such as ThingSpeak, Google Firebase, AWS IoT Core, Microsoft Azure IoT Hub, or a self-hosted server with an MQTT broker (for example, Eclipse Mosquitto), a database and a web dashboard. Notification of users can be implemented via SMS, e-mail, push notifications or messenger bots (for example, the Telegram Bot API, which is free and widely used in Uzbekistan).

Based on this analysis, the proposed system uses MQTT as the main protocol for sensor data and events, edge processing of video on the central unit, a web dashboard for monitoring and the Telegram Bot API for alerts.

## 1.4. Artificial intelligence methods for detecting the driver's state

**Artificial intelligence (AI)** is a field of computer science that develops systems capable of performing tasks that normally require human intelligence, such as recognising images and speech, making decisions and learning from experience. **Machine learning** is a subfield of AI in which the system learns patterns from data instead of following explicitly programmed rules. **Deep learning** is a subfield of machine learning based on artificial neural networks with many layers, which can automatically learn features from raw data such as images. **Computer vision** applies these methods to the analysis of images and video.

A vision-based driver monitoring system usually performs the following processing pipeline for every video frame:

1. capture of the frame from the camera;
2. face detection — finding the region of the image that contains the driver's face;
3. facial landmark detection — finding the coordinates of key points of the face (corners of the eyes, eyelids, lips, nose, chin);
4. feature extraction — computing indicators of the driver's state from the landmarks or from image regions (degree of eye opening, mouth opening, head angles);
5. classification — deciding whether the driver is alert, drowsy or distracted, taking into account how the features change over time;
6. reaction — generating a warning if a dangerous state is detected.

**Face detection.** The classical **Viola–Jones** method [12] uses Haar-like features, an integral image for fast computation and a cascade of boosted classifiers. It works very fast, but is sensitive to head rotation and lighting. The **Histogram of Oriented Gradients (HOG)** method combined with a linear Support Vector Machine (SVM) [13] is more robust and is used, for example, in the dlib library. Modern detectors are based on convolutional neural networks (for example, SSD-based detectors and Google's BlazeFace), which offer the best accuracy and robustness and, thanks to optimisation, work in real time even on mobile devices.

**Facial landmark detection.** The dlib library implements the method of Kazemi and Sullivan [14], based on an ensemble of regression trees, which locates 68 landmarks on the face in about a millisecond. The **MediaPipe Face Mesh** model developed by Google [4] uses a lightweight neural network to estimate 468 three-dimensional landmarks of the face in real time on a CPU or a mobile GPU. MediaPipe is more robust to head rotation than dlib, provides more detailed eye and lip contours and is easy to use from Python, so it was chosen for this work.

**Eye Aspect Ratio (EAR).** Soukupová and Čech [3] proposed a simple and effective measure of eye opening computed from six landmarks around each eye: p₁ and p₄ are the eye corners, p₂ and p₃ are points on the upper eyelid, and p₆ and p₅ are the corresponding points on the lower eyelid:

$$EAR = \frac{\lVert p_2 - p_6 \rVert + \lVert p_3 - p_5 \rVert}{2\,\lVert p_1 - p_4 \rVert} \qquad (1.1)$$

The numerator is the sum of the two vertical distances between the eyelids and the denominator is the horizontal width of the eye. When the eye is open, EAR is approximately constant (typically about 0.25–0.35, depending on the person); when the eye closes, it quickly drops toward zero. Because it is a ratio, EAR does not depend on the distance between the face and the camera. The values for the left and right eyes are usually averaged. A blink is a short drop of EAR lasting a few frames, while drowsiness is indicated by EAR remaining below a threshold (for example, 0.2–0.25) for a longer period, for example more than 1–2 seconds.

The six landmarks and the behaviour of EAR are illustrated in Figure 1.1: when the eye closes, the vertical distances shrink while the width stays the same, so EAR drops sharply; a blink appears as a short, narrow dip, and a prolonged eye closure as a long plateau of low values.

![Figure 1.1. Eye landmarks p₁…p₆ used in formula (1.1) for an open and a closed eye, and EAR measured with the prototype (Section 3.4.2)](figures/fig1_1_ear.png)

*Figure 1.1. Eye landmarks p₁…p₆ used in formula (1.1) for an open and a closed eye (left), and the EAR signal measured with the developed prototype, showing blinks and two eye closures (right)*

**PERCLOS.** A widely accepted measure of drowsiness is **PERCLOS** (PERcentage of eyelid CLOSure) — the proportion of time within a given interval (for example, one minute) during which the eyes are at least 80% closed. Research carried out for the U.S. Federal Highway Administration showed that PERCLOS is one of the most reliable indicators of reduced alertness [15]. Unlike a single long eye closure, PERCLOS captures the gradual development of drowsiness.

**Mouth Aspect Ratio (MAR).** Yawning is detected in a similar way using the ratio of the vertical opening of the mouth to its width:

$$MAR = \frac{\lVert p_{top} - p_{bottom} \rVert}{\lVert p_{left} - p_{right} \rVert} \qquad (1.2)$$

A yawn is detected when MAR exceeds a threshold for a sufficiently long time (to distinguish it from speech). An increase in yawning frequency is an early sign of drowsiness.

**Head pose estimation.** The rotation of the head (yaw — turning left or right, pitch — nodding up and down, roll — tilting) can be estimated by solving the Perspective-n-Point (PnP) problem: the 2D coordinates of several landmarks in the image are matched with their positions on a generic 3D face model, and the rotation is calculated using the camera parameters (the `solvePnP` function in OpenCV). A large yaw or pitch angle maintained for several seconds indicates that the driver is not looking at the road (distraction), and repeated forward nodding indicates drowsiness.

**Convolutional neural networks.** Threshold-based features such as EAR are simple and fast but have limitations: the threshold differs from person to person, and landmark detection becomes unreliable with poor lighting, glasses or strong head rotation. Therefore, many systems use **convolutional neural networks (CNNs)** [16] that classify an image region (for example, an image of the eye) directly. A CNN consists of convolutional layers that automatically learn local image features (edges, textures, shapes), pooling layers that reduce the spatial size, and fully connected layers that perform classification. During training on a labelled dataset, the network's weights are adjusted by the backpropagation algorithm to minimise a loss function.

Training a deep network from scratch requires a large dataset and significant computing resources. The **transfer learning** approach makes it possible to take a network pre-trained on a large general dataset (such as ImageNet) and fine-tune it on a small task-specific dataset. Lightweight architectures such as **MobileNet** [17] and **MobileNetV2** [18] use depthwise separable convolutions to greatly reduce the number of parameters and computations, which makes them suitable for real-time operation on laptops and single-board computers like the Raspberry Pi.

**Temporal analysis.** Drowsiness is a process that develops over time, so single-frame decisions are not sufficient. Systems use counters of consecutive frames, sliding windows (as in PERCLOS) or recurrent neural networks (LSTM) and temporal models that analyse sequences of frames [19].

**Datasets.** Training and evaluating AI models requires labelled data. The most widely used public datasets for driver drowsiness and distraction are listed in Table 1.3.

**Table 1.3. Public datasets for driver state detection**

| Dataset | Content | Use |
|---|---|---|
| MRL Eye Dataset [20] | About 85,000 infrared images of open and closed eyes of 37 people, with and without glasses, under different lighting | Training the eye state classifier |
| YawDD [21] | Videos of drivers in a car talking, singing and yawning | Yawning detection |
| NTHU-DDD [22] | Videos of subjects simulating drowsy and alert driving in various conditions (day, night, glasses, sunglasses) | Drowsiness detection |
| UTA-RLDD [19] | About 30 hours of videos of 60 participants in alert, low-vigilance and drowsy states | Realistic (non-acted) drowsiness detection |
| State Farm Distracted Driver Detection [23] | Images of drivers in 10 classes: safe driving, texting, talking on the phone, drinking, reaching behind, etc. | Distraction classification |

Table 1.4 compares the AI methods considered.

**Table 1.4. Comparison of methods for detecting the driver's state from video**

| Method | Advantages | Disadvantages |
|---|---|---|
| EAR / MAR thresholds | Very fast, no training needed, easy to interpret | Threshold depends on the person, sensitive to landmark errors |
| PERCLOS | Reliable, scientifically validated indicator of drowsiness | Requires an observation window; reacts more slowly than EAR |
| Head pose (solvePnP) | Detects distraction and nodding | Needs a reasonably accurate face model |
| CNN eye state classifier | High accuracy, robust to individual differences | Requires a dataset and training, more computation |
| Temporal deep models (LSTM, 3D CNN) | Capture the dynamics of drowsiness | Large datasets and high computational cost |

Based on this comparison, a **combined approach** is adopted in this thesis: MediaPipe Face Mesh is used for landmark detection; EAR, PERCLOS, MAR and head pose are computed as fast geometric indicators; and a lightweight CNN trained on the MRL Eye Dataset is used as an additional eye state classifier to increase the reliability of the decision. Temporal analysis is performed using frame counters and sliding windows, which provides a good balance between accuracy and computational cost on a laptop or single-board computer.

## Conclusions on Chapter 1

1. The analysis showed that the human factor is the main cause of road accidents, and that drowsiness, distraction, alcohol impairment and sudden health problems are among the most dangerous states of the driver. These states have measurable external and physiological signs, which makes automatic detection possible.
2. Existing driver monitoring systems are either built into new expensive vehicles or are costly professional fleet solutions; most of them detect only one type of dangerous state and do not notify third parties. This confirms the need for a low-cost, universal, multi-sensor system with remote notification.
3. IoT technologies — inexpensive sensors, single-board computers such as the Raspberry Pi, cellular communication and the lightweight MQTT protocol — make it possible to collect data in the vehicle and deliver alerts in real time. Video processing should be performed at the edge for reasons of speed, bandwidth and privacy.
4. Among AI methods, facial landmark detection with MediaPipe combined with the EAR, PERCLOS and MAR indicators, head pose estimation and a lightweight CNN classifier trained with transfer learning offers the best balance of accuracy and speed for real-time operation on low-cost hardware.

These conclusions form the basis for the design of the system presented in Chapter 2.
