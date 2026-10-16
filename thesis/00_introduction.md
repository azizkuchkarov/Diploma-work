# INTRODUCTION

**Relevance of the topic.** Road traffic injuries remain one of the most serious public health problems in the world. According to the World Health Organization, approximately 1.19 million people die each year as a result of road traffic crashes, and tens of millions more suffer non-fatal injuries, many of which lead to lifelong disability [1]. Road traffic injuries are the leading cause of death for children and young people aged 5–29 years [1]. Beyond the human tragedy, road crashes impose a heavy economic burden on national economies, costing most countries a significant share of their gross domestic product through medical care, lost productivity and property damage.

A large proportion of road accidents is caused not by technical failures of vehicles or by poor road infrastructure, but by the condition and behaviour of the driver. Driver fatigue, drowsiness, distraction and driving under the influence of alcohol are among the most dangerous of these human factors. Studies based on naturalistic driving data indicate that drowsiness is a contributing factor in roughly 9.5% of all crashes and in an even higher share of crashes that result in serious injury [2]. Unlike speeding or traffic violations, drowsiness and distraction are difficult to detect from outside the vehicle, and the driver is often unaware of the degree to which their own alertness has decreased. A driver who falls asleep for only two or three seconds at a speed of 90 km/h travels more than 50 metres without any control over the vehicle.

The Republic of Uzbekistan pays considerable attention to improving road safety. The growth of the vehicle fleet, the development of intercity and freight transport, and the increasing number of long-distance drivers make the problem of monitoring the driver's condition particularly urgent for the country. Long-haul truck drivers, taxi and public transport drivers, who spend many hours behind the wheel, are especially exposed to fatigue-related risks.

At the same time, recent advances in two technological areas create new opportunities for solving this problem. The first is the **Internet of Things (IoT)**, which makes it possible to connect inexpensive sensors and embedded devices to a network, to collect data about the vehicle and the driver in real time, and to transmit this data to remote servers and mobile devices. The second is **Artificial Intelligence (AI)**, and in particular computer vision and deep learning, which allow a computer to analyse video of the driver's face and recognise signs of drowsiness — closed eyes, frequent blinking, yawning, and head nodding — with high accuracy [3], [4].

Commercial driver monitoring systems already exist in some premium vehicles, but they are expensive, tied to specific car manufacturers, and generally unavailable for the older and mid-range vehicles that make up the majority of the fleet in developing countries. There is therefore a clear need for an affordable, universal system that can be installed in any vehicle, that combines AI-based analysis of the driver's state with IoT-based data collection and remote notification, and that can not only warn the driver but also inform relatives or emergency services in critical situations.

All of the above determines the relevance of the topic of this graduation thesis.

**Aim of the work.** The aim of this thesis is to design and develop an intelligent safety monitoring system for drivers that uses artificial intelligence to detect drowsiness and distraction in real time and Internet of Things technologies to collect sensor data, transmit it to a monitoring platform and deliver alerts in dangerous situations.

**Objectives of the work.** To achieve this aim, the following objectives were set:

1. To analyse the statistics and causes of road accidents related to the driver's condition, and to review existing driver monitoring systems.
2. To study IoT technologies, sensors and communication protocols applicable to in-vehicle monitoring.
3. To study artificial intelligence and computer vision methods for detecting driver drowsiness and distraction.
4. To design the architecture of the intelligent monitoring system, including the edge device, the communication layer, the server side and the user interface.
5. To train and evaluate a deep learning model for classifying the driver's eye state on a public dataset.
6. To implement a software prototype that performs real-time drowsiness detection from a camera, simulates IoT sensors, transmits data via the MQTT protocol, displays it on a monitoring dashboard and sends alerts.
7. To test the prototype experimentally and evaluate its accuracy and response time.

**Object of the research.** The process of monitoring the physiological and behavioural state of a vehicle driver.

**Subject of the research.** Methods, algorithms and software tools based on artificial intelligence and the Internet of Things for real-time detection of dangerous driver states and notification of the driver and third parties.

**Research methods.** The work uses methods of system analysis, comparative analysis of existing solutions, computer vision (facial landmark detection, Eye Aspect Ratio and Mouth Aspect Ratio calculation), machine learning and deep learning (convolutional neural networks), software engineering, simulation modelling of IoT devices, and experimental evaluation using standard performance metrics (accuracy, precision, recall, F1-score).

**Scientific novelty of the work** consists of the following:

- an architecture of a driver safety monitoring system is proposed that combines camera-based AI analysis of the driver's face with data from multiple IoT sensors (heart rate, alcohol, acceleration, location) in a single decision-making module;
- a combined drowsiness detection approach is developed that uses both geometric facial features (Eye Aspect Ratio, Mouth Aspect Ratio) and a convolutional neural network classifier of eye state, which increases the reliability of detection;
- a multi-level alert scheme is proposed in which the system's response (local warning, notification of relatives, emergency message with GPS coordinates) depends on the severity and duration of the detected dangerous state.

**Practical significance of the work.** The developed system can be implemented on low-cost hardware (single-board computers such as Raspberry Pi, an ordinary camera and widely available sensors) and installed in any vehicle regardless of its make and age. It can be used by individual drivers, taxi and logistics companies for fleet monitoring, and public transport operators. The results of the work can also be used in the educational process in courses related to the Internet of Things, artificial intelligence and embedded systems.

**Structure of the thesis.** The thesis consists of an introduction, three chapters, a conclusion, a list of references and appendices.

The **first chapter** analyses the problem of road accidents caused by the driver's condition, reviews existing driver monitoring systems, and examines IoT technologies and artificial intelligence methods used for detecting drowsiness and distraction.

The **second chapter** describes the requirements for the system and presents its architecture, the selection of hardware components, the design of the AI model, and the organisation of data transmission and storage.

The **third chapter** describes the software implementation of the prototype, the alert system and the monitoring dashboard, and presents the results of experimental testing and an assessment of the economic efficiency of the system.

The **conclusion** summarises the main results of the work. The **appendices** contain the source code of the developed software.
