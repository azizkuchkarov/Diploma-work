# INTRODUCTION

**Relevance of the topic.** About 1.19 million people die in road traffic crashes every year, and road injuries are the leading cause of death of people aged 5–29 years (World Health Organization, 2023). A large share of crashes is caused by the condition of the driver rather than by the vehicle or the road. Drowsiness alone contributes to about 9.5% of all crashes (Owens et al., 2018), and a driver who falls asleep for two seconds at 90 km/h travels 50 metres without control. For Uzbekistan, with its growing vehicle fleet and many long-distance, taxi and public transport drivers, monitoring the driver's condition is an urgent task. The Internet of Things (IoT) and artificial intelligence (AI) make such monitoring possible: inexpensive sensors and embedded computers collect data in the vehicle, and computer vision recognises signs of drowsiness on the driver's face (Kartynnik et al., 2019; Soukupová & Čech, 2016). However, commercial driver monitoring systems are built only into new, expensive vehicles. An affordable system that can be installed in any vehicle and can also notify relatives or emergency services is therefore needed.

**Aim of the work.** The aim of the work is to create an affordable intelligent safety monitoring system for drivers that detects drowsiness and distraction in real time with AI and uses IoT technologies to collect sensor data, transmit it to a monitoring platform and deliver alerts in dangerous situations.

**Objectives of the work.** To achieve the aim, the following objectives were set:

1. To analyse the causes of driver-related accidents, existing monitoring systems and recent publications, and to formulate the research problem and hypothesis.
2. To select IoT technologies, sensors, protocols and computer vision methods suitable for low-cost hardware.
3. To design the architecture of the system: the edge device, the communication layer, the server and the user interface.
4. To train and evaluate a CNN eye state classifier on people not seen during training.
5. To implement a software prototype with real-time detection, simulated IoT sensors, MQTT transmission, a dashboard and alerts.
6. To test the prototype, verify the hypothesis and assess the economic efficiency of the system.

**Research hypothesis.** The fusion of geometric facial indicators with individually calibrated thresholds and a lightweight CNN, combined with IoT sensor data in a multi-level risk model and processed at the edge, makes it possible to detect dangerous driver states in real time on commodity hardware without false alarms during normal driving, while transmitting only a small volume of data instead of video (Section 1.5).

**Object of the research** is the process of monitoring the physiological and behavioural state of a vehicle driver. **Subject of the research** is AI- and IoT-based methods, algorithms and software for real-time detection of dangerous driver states and notification of the driver and third parties.

**Research methods.** The work follows the design science methodology (Wieringa, 2014). Comparative analysis was used to study existing solutions; computer vision (facial landmarks, EAR, MAR, head pose) to extract features of the driver's state; deep learning with transfer learning to build the eye state classifier; software engineering and simulation of IoT devices to implement the prototype. The hypothesis was verified by an offline experiment, a guided real-time experiment with known ground truth and scenario testing, using accuracy, F1-score, ROC AUC, detection rate, reaction time and frame rate.

**Scientific novelty and innovation** consist of the following:

- an edge-based architecture **has been proposed** that combines camera-based AI analysis of the driver's face with data from inexpensive IoT sensors (heart rate, alcohol, acceleration, location) in one decision-making module;
- eye-closure detection **has been improved** by fusing an individually calibrated EAR threshold with a lightweight CNN and by temporal analysis robust to noisy frames and to the loss of the face;
- the multi-level alert scheme **has been further developed**, so that the reaction ranges from a local warning to an emergency message with GPS coordinates and escalates when the driver does not react;
- a **repeatable evaluation method has been developed**: a guided experiment with a fixed protocol and offline replay of the recorded features.

**Practical significance of the results.** The system can be built from widely available components for about 184 USD per vehicle and installed in any vehicle. It can be used by individual drivers, taxi and logistics companies and public transport operators, and in teaching IoT and AI courses.

**Publications.** At the time of submission, the results of the thesis have not yet been published.

**Structure of the thesis.** The thesis consists of an introduction, three chapters, conclusions, a bibliography and annexes; it contains {{N_PAGES}} pages, {{N_FIGURES}} figures, {{N_TABLES}} tables and {{N_SOURCES}} sources. Chapter 1 analyses the problem, existing systems and recent research and formulates the hypothesis. Chapter 2 presents the design of the system and the research methodology. Chapter 3 describes the implementation, the experiments, the economic assessment and the discussion of the results.
