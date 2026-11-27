# ABSTRACT

The thesis contains {{N_PAGES}} pages, {{N_FIGURES}} figures, {{N_TABLES}} tables and {{N_ANNEXES}} annexes; {{N_SOURCES}} sources were analysed and cited.

**Key words:** artificial intelligence, convolutional neural network, driver drowsiness detection, edge computing, Internet of Things, MQTT, road safety.

The **object** of the research is the process of monitoring the physiological and behavioural state of a vehicle driver. The **aim** of the work is to create an affordable intelligent safety monitoring system for drivers that detects drowsiness and distraction in real time with artificial intelligence and uses Internet of Things (IoT) technologies to collect sensor data, transmit it to a monitoring platform and deliver alerts in dangerous situations. The objectives include the analysis of existing systems and recent research, the design of the system architecture, the training of an eye state classifier, the implementation of a software prototype and its experimental evaluation.

The work follows the design science methodology. The following **methods and tools** were used: computer vision (MediaPipe facial landmarks, Eye Aspect Ratio, PERCLOS, Mouth Aspect Ratio, head pose estimation), deep learning with transfer learning (MobileNetV2, TensorFlow/Keras), the MQTT protocol (Eclipse Mosquitto), Python, SQLite, FastAPI, a web dashboard (ECharts, Leaflet) and the Telegram Bot API.

The **results and novelty** are as follows. An edge-based architecture was proposed that combines camera-based analysis of the driver's face with data from inexpensive IoT sensors (heart rate, alcohol, acceleration, location) in one decision-making module. Eye-closure detection was improved by fusing an individually calibrated EAR threshold with a lightweight CNN and by noise-robust temporal analysis. A four-level alert scheme was developed, in which the reaction ranges from a local warning to a Telegram message with GPS coordinates. The CNN (411 thousand parameters, 3.1 ms inference) reached 89.2% accuracy, a 90.6% F1-score and a ROC AUC of 0.951 on people not seen during training. In a guided real-time experiment, all 10 eye-closure trials were detected within one video frame after the threshold duration, at 25.6 frames per second, without false alarms during normal driving. Scenario testing confirmed the correct reaction to alcohol, a crash and critical heart rate, with a message delay of 19–30 ms.

The **main characteristics** of the system are a hardware cost of about 184 USD per vehicle and a data volume of about 4.4 MB per hour, because video never leaves the vehicle. The system is a laboratory prototype and **has not been implemented** in production. It can be used by individual drivers, taxi and logistics companies and public transport operators. The **economic assessment** showed that, for a fleet of 20 vehicles, the system pays for itself if it prevents one accident with a damage of 5,000 USD in two years. Further research should include a test with real sensors in a moving vehicle and an experiment with a group of drivers.

# STATEMENT OF INDEPENDENT WORK

I, Aziz Kuchkarov, declare that this master's qualification work, "Intelligent Safety Monitoring System for Drivers Using IoT and AI", is my own independent work. All sources of information that were used are cited in the text and listed in the bibliography. All results presented in the work were obtained by me personally. Generative artificial intelligence services were used only as auxiliary tools, in accordance with the regulations of the University.

I agree that this work may be published in the electronic open-access archive of IT Park University.

Date: «\_\_\_» \_\_\_\_\_\_\_\_\_\_\_\_ 2026

Signature: \_\_\_\_\_\_\_\_\_\_\_\_

TOCMARKER

# ACKNOWLEDGMENTS

I would like to express my sincere gratitude to my scientific supervisor, Yevheniia Yakovenko, PhD, Associate Professor of Lviv Polytechnic National University, for valuable advice, guidance and support at every stage of this work. I am also grateful to the teachers of IT Park University for the knowledge acquired during my studies and to my family for their patience and encouragement.

# LIST OF ABBREVIATIONS

| Abbreviation | Definition |
|---|---|
| ADDW | Advanced Driver Distraction Warning |
| AI | Artificial Intelligence |
| API | Application Programming Interface |
| CNN | Convolutional Neural Network |
| CPU | Central Processing Unit |
| DDAW | Driver Drowsiness and Attention Warning |
| EAR | Eye Aspect Ratio |
| ECG | Electrocardiogram |
| EEG | Electroencephalogram |
| GPIO | General-Purpose Input/Output |
| GPS | Global Positioning System |
| HOG | Histogram of Oriented Gradients |
| I²C | Inter-Integrated Circuit (serial bus) |
| IoT | Internet of Things |
| IR | Infrared |
| JSON | JavaScript Object Notation |
| LSTM | Long Short-Term Memory |
| MAR | Mouth Aspect Ratio |
| MQTT | Message Queuing Telemetry Transport |
| NCAP | New Car Assessment Programme |
| PERCLOS | Percentage of Eyelid Closure |
| PnP | Perspective-n-Point |
| QoS | Quality of Service |
| REST | Representational State Transfer |
| ROC AUC | Area Under the Receiver Operating Characteristic Curve |
| RQ | Research Question |
| SVM | Support Vector Machine |
| UART | Universal Asynchronous Receiver-Transmitter |

# LIST OF FIGURES

LOFMARKER

# LIST OF TABLES

LOTMARKER
