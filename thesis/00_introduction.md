# INTRODUCTION

**Relevance of the topic.** Road traffic injuries remain one of the most serious public health problems in the world. According to the World Health Organization, approximately 1.19 million people die each year as a result of road traffic crashes, and tens of millions more suffer non-fatal injuries, many of which lead to lifelong disability (World Health Organization, 2023). Road traffic injuries are the leading cause of death for children and young people aged 5–29 years (World Health Organization, 2023). Beyond the human tragedy, road crashes impose a heavy economic burden on national economies, costing most countries a significant share of their gross domestic product through medical care, lost productivity and property damage.

A large proportion of road accidents is caused not by technical failures of vehicles or by poor road infrastructure, but by the condition and behaviour of the driver. Driver fatigue, drowsiness, distraction and driving under the influence of alcohol are among the most dangerous of these human factors. Studies based on naturalistic driving data indicate that drowsiness is a contributing factor in roughly 9.5% of all crashes and in an even higher share of crashes that result in serious injury (Owens et al., 2018). Unlike speeding or traffic violations, drowsiness and distraction are difficult to detect from outside the vehicle, and the driver is often unaware of the degree to which their own alertness has decreased. A driver who falls asleep for only two or three seconds at a speed of 90 km/h travels more than 50 metres without any control over the vehicle.

The Republic of Uzbekistan pays considerable attention to improving road safety. The growth of the vehicle fleet, the development of intercity and freight transport, and the increasing number of long-distance drivers make the problem of monitoring the driver's condition particularly urgent for the country. Long-haul truck drivers, taxi and public transport drivers, who spend many hours behind the wheel, are especially exposed to fatigue-related risks.

At the same time, recent advances in two technological areas create new opportunities for solving this problem. The first is the **Internet of Things (IoT)**, which makes it possible to connect inexpensive sensors and embedded devices to a network, to collect data about the vehicle and the driver in real time, and to transmit this data to remote servers and mobile devices. The second is **Artificial Intelligence (AI)**, and in particular computer vision and deep learning, which allow a computer to analyse video of the driver's face and recognise signs of drowsiness — closed eyes, frequent blinking, yawning, and head nodding — with high accuracy (Kartynnik et al., 2019; Soukupová & Čech, 2016).

Commercial driver monitoring systems already exist in some premium vehicles, but they are expensive, tied to specific car manufacturers, and generally unavailable for the older and mid-range vehicles that make up the majority of the fleet in developing countries. There is therefore a clear need for an affordable, universal system that can be installed in any vehicle, that combines AI-based analysis of the driver's state with IoT-based data collection and remote notification, and that can not only warn the driver but also inform relatives or emergency services in critical situations.

All of the above determines the relevance of the topic of this master's thesis.

**Aim of the work.** The aim of this thesis is to create an affordable intelligent safety monitoring system for drivers that detects drowsiness and distraction in real time with artificial intelligence and uses Internet of Things technologies to collect sensor data, transmit it to a monitoring platform and deliver alerts in dangerous situations.

**Objectives of the work.** To achieve this aim, the following objectives were set:

1. To analyse the causes of road accidents related to the driver's condition and the existing driver monitoring systems, and to identify their drawbacks.
2. To analyse recent scientific publications on AI-based driver state detection and IoT technologies, and to formulate the research problem, the hypothesis and the research questions.
3. To select IoT technologies, sensors, communication protocols and computer vision methods suitable for in-vehicle monitoring on low-cost hardware.
4. To design the architecture of the system, including the edge device, the communication layer, the server side and the user interface.
5. To train and evaluate a deep learning model for classifying the driver's eye state on a public dataset, using people not seen during training for the test.
6. To implement a software prototype that performs real-time drowsiness and distraction detection from a camera, simulates IoT sensors, transmits data via the MQTT protocol, displays it on a monitoring dashboard and sends alerts.
7. To test the prototype experimentally, to verify the hypothesis and to assess the economic efficiency of the system.

**Research hypothesis.** It is assumed that the fusion of geometric facial indicators with individually calibrated thresholds and a lightweight CNN eye state classifier, combined with data from inexpensive IoT sensors in a multi-level risk model and processed at the edge, makes it possible to detect dangerous driver states in real time on commodity hardware without false alarms during normal driving, while transmitting only a small volume of event data instead of video. The hypothesis and the research questions are formulated in detail in Section 1.5.

**Object of the research.** The process of monitoring the physiological and behavioural state of a vehicle driver.

**Subject of the research.** Methods, algorithms and software tools based on artificial intelligence and the Internet of Things for real-time detection of dangerous driver states and notification of the driver and third parties.

**Research methods.** The work follows the design science methodology (Wieringa, 2014). System analysis and comparative analysis were used to study the problem and existing solutions (Chapter 1). Methods of computer vision (facial landmark detection, calculation of the Eye Aspect Ratio, the Mouth Aspect Ratio and head pose) were used to extract features of the driver's state. Deep learning with transfer learning was used to build the eye state classifier. Software engineering methods and simulation modelling of IoT devices were used to implement the prototype (Chapters 2 and 3). A controlled offline experiment, a guided real-time experiment with known ground truth and scenario testing were used to verify the hypothesis (Chapter 3). The results were evaluated with standard metrics: accuracy, precision, recall, F1-score, ROC AUC, detection rate, reaction time and frame rate.

**Scientific novelty and innovation of the work** consist of the following:

- an architecture of a driver safety monitoring system **has been proposed** that combines camera-based AI analysis of the driver's face with data from several inexpensive IoT sensors (heart rate, alcohol, acceleration, location) in one edge-based decision-making module; unlike the analysed research prototypes, which use only the camera, it covers drowsiness, distraction, alcohol impairment, health problems and crashes;
- the eye-closure detection method **has been improved** by a fusion rule that combines an individually calibrated EAR threshold with a lightweight CNN classifier, together with temporal analysis that is robust to single noisy frames and to the loss of the face during a head turn;
- the multi-level alert scheme **has been further developed**: the reaction of the system (local warning, notification of relatives, emergency message with GPS coordinates) depends on the severity and duration of the dangerous state and escalates when warnings are repeated or the driver does not react;
- a **repeatable method** for evaluating a driver monitoring system **has been developed**: a guided experiment with a fixed protocol and known ground truth, with offline replay of the recorded features to compare decision rules on the same data.

**Practical significance of the work.** The developed system can be implemented on low-cost hardware (a single-board computer such as the Raspberry Pi, an ordinary or infrared camera and widely available sensors) for about 184 USD per vehicle. It can be installed in any vehicle regardless of its make and age. It can be used by individual drivers, by taxi and logistics companies for fleet monitoring, and by public transport operators. The results of the work can also be used in teaching courses related to the Internet of Things, artificial intelligence and embedded systems.

**Publications.** [To be completed: list the articles, conference theses or presentations in which the results of the thesis were published or presented, for example: "The main results of the thesis were presented at …".]

**Structure of the thesis.** The thesis consists of an introduction, three chapters, conclusions, a bibliography and annexes. It contains {{N_PAGES}} pages, {{N_FIGURES}} figures and {{N_TABLES}} tables, and the bibliography includes {{N_SOURCES}} sources.

The **first chapter** analyses the problem of road accidents caused by the driver's condition, reviews existing driver monitoring systems, IoT technologies and AI methods for detecting drowsiness and distraction, and analyses recent research. At the end of the chapter, the research problem, the hypothesis and the research questions are formulated.

The **second chapter** describes the requirements for the system and presents its architecture, the selection of hardware components, the design of the AI module, the risk assessment logic, the organisation of data transmission and storage, and the research methodology.

The **third chapter** describes the software implementation of the prototype, the alert system and the monitoring dashboard, presents the results of the experiments and the economic assessment, and discusses the verification of the hypothesis, the comparison with analogues and the limitations of the work.

The **conclusions** summarise the main results of the work. The **annexes** contain the summary in Uzbek, the project plan, the presentation slides and the supervisor's review.
