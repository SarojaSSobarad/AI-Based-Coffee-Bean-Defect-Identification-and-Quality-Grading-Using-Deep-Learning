# Coffee Bean Defect Identification and Quality Grading Using Deep Learning

An AI-powered web application that detects individual coffee beans from an uploaded image, classifies their defects using deep learning, and estimates the overall quality grade based on image-based defect statistics.

The project combines computer vision, deep learning, image segmentation, and a Flask-based web interface to provide an automated approach to coffee bean quality assessment.

## Project Overview

Manual coffee bean quality inspection can be time-consuming and depends on visual examination. This project aims to automate the identification of coffee bean defects and provide an image-based quality assessment.

The application accepts an image containing multiple green Arabica coffee beans, detects and separates individual beans, classifies each bean into one of seven defect categories, and calculates defect statistics to estimate the quality grade.

**Note:** The reported grades are software-based estimates from detected beans. They are not an official Specialty Coffee Association (SCA) 350 g physical sample assessment.

## Key Features

- **Coffee Bean Detection:** Detects coffee beans from uploaded images.
- **Bean Segmentation:** Separates individual beans using detection and image-processing techniques.
- **Seven-Class Defect Classification:** Identifies healthy beans and six defect-related categories.
- **Defect Statistics:** Calculates class-wise bean counts and defect prevalence.
- **Quality Assessment:** Estimates Grade A, B, or C using image-based defect-equivalent rates.
- **Visual Results:** Displays annotated images and classification results.
- **Classification Confidence:** Displays detection and classification confidence for individual beans.
- **Result Visualization:** Presents defect distribution using charts.
- **Analysis History:** Allows users to revisit recent results saved in browser storage.
- **Report Generation:** Provides options to copy or download analysis reports.

## Technologies Used

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Web Framework | Flask |
| Deep Learning | TensorFlow, Keras |
| Classification Model | MobileNetV2 |
| Object Detection | YOLOE |
| Image Processing | OpenCV |
| Image Segmentation | OpenCV segmentation and watershed processing |
| Text Encoder | MobileCLIP |
| Frontend | HTML, CSS, JavaScript |
| Model Evaluation | Accuracy, Precision, Recall, F1-score, Confusion Matrix |

## Seven Coffee Bean Classification Categories

The proposed system classifies coffee beans into the following seven categories:

| Sl. No. | Classification Category | Description |
|---|---|---|
| 1 | Full Black | Coffee beans exhibiting complete black discoloration. |
| 2 | Full Sour | Coffee beans exhibiting complete sour-related discoloration. |
| 3 | Healthy | Coffee beans without the targeted visible defects. |
| 4 | Partial Black | Coffee beans exhibiting partial black discoloration. |
| 5 | Partial Sour | Coffee beans exhibiting partial sour-related discoloration. |
| 6 | Severe Insect Damage | Coffee beans exhibiting severe visible insect damage. |
| 7 | Slight Insect Damage | Coffee beans exhibiting slight visible insect damage. |

## System Workflow

The application follows the workflow below:

1. The user uploads a coffee bean image through the Flask web interface.
2. The uploaded image is validated and preprocessed.
3. The detection and segmentation module identifies individual coffee beans.
4. OpenCV image-processing techniques are used when additional bean separation is required.
5. Individual bean crops are resized and normalized.
6. The trained MobileNetV2-based classifier predicts the defect category of each detected bean.
7. Defect statistics and defect-equivalent values are calculated.
8. The system estimates the overall quality grade.
9. Annotated images, charts, classification details, and the final report are displayed to the user.

## Quality Grading Methodology

### 6. Severity Scoring

The system uses defect prevalence and category-based defect equivalents to calculate the overall quality.

#### 1. Defect Prevalence

Let:

- **N** = Total number of detected coffee beans
- **H** = Number of healthy coffee beans

\[
\text{Defect Prevalence}
=
\frac{N-H}{N}\times100
\]

#### 2. Category-Based Defect Calculation

The system calculates defect equivalents separately for each category:

- **Category 1 Equivalents:** \(FB + FS + (SI / 5)\)
- **Category 2 Equivalents:** \((PB / 3) + (PS / 3) + (SLI / 10)\)

Where:

- **FB** = Full Black
- **FS** = Full Sour
- **SI** = Severe Insect Damage
- **PB** = Partial Black
- **PS** = Partial Sour
- **SLI** = Slight Insect Damage

#### 3. Total Defect Equivalents

\[
\text{Total Equivalents}
=
C1+C2
\]

Where **C1** is the Category 1 equivalent total and **C2** is the Category 2 equivalent total.

#### 4. Equivalent Rate Calculation

\[
\text{Equivalent Rate}
=
\frac{\text{Total Equivalents}}{N}\times100
\]

### 7. Quality Grading

Coffee beans are graded according to the severity score:

- **Grade A:** High Quality
- **Grade B:** Moderate Quality
- **Grade C:** Low Quality

For images containing more than one detected bean, the system assigns grades according to the following thresholds:

| Equivalent Rate per 100 Beans | Grade | Quality |
|---|---|---|
| Less than or equal to 5 | A | High Quality |
| Greater than 5 and less than or equal to 10 | B | Moderate Quality |
| Greater than 10 | C | Low Quality |

#### 6. Special Rule for Single Bean Detection

When only one bean is detected, the system applies a separate grading rule:

- Healthy → Grade A
- Category 2 Defect → Grade B
- Category 1 Defect → Grade C

## Application Screenshots

The screenshots below illustrate the application interface and the complete image-analysis workflow.

### 1. Web Interface and Landing Page

The landing page introduces the CoffeeVision application and provides quick access to bean analysis, the workflow explanation, and the analysis history.

![CoffeeVision web interface](screenshots/web_interface_1.png)

### 2. Analysis Workflow

The application guides the user through four stages: uploading an image, detecting and locating beans, classifying each bean, and calculating the overall quality grade.

![CoffeeVision analysis workflow](screenshots/web_interface_2.png)

### 3. Coffee Bean Detection and Defect Classification

The detection result highlights each identified bean with a bounding box and class label. The dashboard also summarizes the total beans detected, healthy beans, defective beans, defect prevalence, and estimated quality grade.

![Coffee bean detection and classification result](screenshots/defect_detection.png)

### 4. Severity and Defect-Equivalent Calculation

This view explains the SCA-referenced defect-equivalent values used for grading. It lists each defect category, the number of affected beans, and the calculated Category 1 and Category 2 totals.

![Severity and defect-equivalent calculation](screenshots/severity_calculation.png)

### 5. Analysis History

Previous analyses are stored in browser local storage and displayed with key information such as bean count, healthy-bean count, defective-bean count, defect prevalence, quality grade, and inspection date.

![Analysis history page](screenshots/history_analysis.png)

### 6. Per-Bean Analysis and Report Generation

The report view shows each detected bean's classification confidence and detection confidence. It also provides options to copy or download the complete inspection report and to begin another analysis.

![Per-bean analysis and report generation](screenshots/report_generation.png)

## Project Structure

```text
Coffee-Bean-Defect-Classification/
│
├── app.py
├── annotator.py
├── bean_detector.py
├── severity.py
├── train_model.py
├── evaluate_model.py
├── augment_train.py
│
├── templates/
├── static/
├── utils/
├── tests/
├── weights/
├── artifacts/
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Execution

### Prerequisites

- Python 3.10
- Git
- Visual Studio Code (recommended)
- Windows operating system (for the commands below)

### 1. Clone the Repository

```bash
git clone https://github.com/SarojaSSobarad/Coffee-Bean-Defect-Classification.git
```

### 2. Navigate to the Project Directory

```bash
cd Coffee-Bean-Defect-Classification
```

### 3. Create a Virtual Environment

```powershell
py -3.10 -m venv .venv
```

### 4. Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 6. Verify Model Files

Ensure that the required classifier, detection weights, and MobileCLIP text encoder are available in the locations expected by the application.

### 7. Run the Application

```powershell
python app.py
```

### 8. Open the Application

Open the following URL in your web browser:

```text
http://127.0.0.1:5000
```

Upload a clear coffee bean image and select **Analyze** to obtain the detection, classification, defect statistics, and estimated quality grade.

## Model Evaluation

The classification model can be evaluated using the held-out test dataset.

Run:

```powershell
python evaluate_model.py
```

The evaluation script reports:

- Overall classification accuracy.
- Per-class precision.
- Per-class recall.
- Per-class F1-score.
- Confusion matrix.

Generated evaluation results are saved under:

```text
artifacts/evaluation/
```

Model performance should be assessed using held-out test data rather than training accuracy.

## Unit Testing

Run the focused project tests using:

```powershell
python -m unittest discover -s tests -v
```

## Important Notes and Limitations

- The application supports JPG, JPEG, and PNG image uploads up to 50 MB.
- Detection and classification statistics are based on the beans successfully detected by the system.
- Crowded, overlapping, or poorly visible beans may affect detection and segmentation.
- Classification confidence is not equivalent to model accuracy.
- Uploaded images are processed in memory and are not saved to disk.
- Recent analysis history is stored in the browser's local storage and is specific to that browser.
- The quality grade is an image-based estimate and should not be considered an official physical coffee grading result.

## Future Improvements

- Improve the detection and separation of touching and overlapping coffee beans.
- Expand the classification dataset to include additional coffee bean defect categories.
- Improve model generalization under different lighting and background conditions.
- Extend the system for larger-scale coffee bean quality assessment.

## Author

**Saroja Shivayogi Sobarad**

B.E. – Artificial Intelligence and Machine Learning

**Project:** Coffee Bean Defect Identification and Quality Grading Using Deep Learning