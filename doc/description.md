
# AndemtaBot
> **«እያንዳንዱ በተቀበለው የጸጋ ስጦታ መጠን እግዚአብሔርን ልዩ ልዩ ጸጋ መልካም መጋቢዎች ሆነችሁ፥ እርስ በእርሳችሁ አገልግሉ።»**  
> — *፩ኛ የጴጥሮስ መልእክት ፬:፲*

## Overview

The **AndemtaBot** is a collaborative Bible-study and quiz management platform built directly within Telegram. It combines the familiar functionality of Telegram bots with powerful tools for creating, sharing, managing, analyzing, and collaborating on Bible-study workbooks and quizzes.

The platform is designed for individuals, study groups, churches, teachers, and administrators who want to organize Bible-study activities, conduct quizzes, track participation, and gain meaningful insights from study and quiz data all without requiring users to leave Telegram.

It will be organized around **workbooks**. A workbook can contain multiple quizzes and can be shared with other users according to permissions defined by its creator. 
# **The bot will inherit all the functionalities of the official telegram bot.**

---

## Key Features

### 1. Telegram Bot Functionality

The platform inherits the core capabilities and interaction model of the **official Telegram Bot platform**, allowing users to interact with the service naturally through Telegram.

Users can access study materials, quizzes, workbooks, results, and other functionality directly through Telegram's familiar chat interface.

---

### 2. Collaborative Workbooks

Users can create their own **Bible-study workbooks** and share them with other users.

A workbook may contain multiple quizzes, study materials, questions, and associated data. The creator can invite other users to collaborate and assign appropriate permissions.

Depending on their permissions, collaborators may be able to:

- View a workbook
- Modify quizzes
- Add new quizzes
- Edit questions
- Review results
- Analyze statistics
- Manage workbook content

This permission-based collaboration allows multiple people to work on the same study material without tightly coupling users to one another.

---

### 3. Multiple Quizzes per Workbook

A single workbook can contain **multiple quizzes**, allowing users to organize an entire Bible-study curriculum or topic within one workspace.

For example:

```text
Bible Study Workbook
├── Quiz 1 — Genesis
├── Quiz 2 — Exodus
├── Quiz 3 — Psalms
├── Quiz 4 — Proverbs
├── Quiz 5 — New Testament
└── Quiz 6 — Gospel Knowledge
````

The workbook itself can then be shared with a study group or other collaborators.

---

### 4. Customizable Permissions

Workbook creators have control over who can access and modify their workbooks.

The permission system allows creators and administrators to determine what each collaborator can do.

Possible roles include:

* **Viewer** — Can view the workbook and its content
* **Contributor** — Can contribute content
* **Editor** — Can modify quizzes and workbook content
* **Administrator** — Can manage the workbook and its users

The permission model can be extended as the system evolves.

---

### 5. Multiple Administrators

The platform supports **multiple administrators**, allowing churches, study groups, organizations, or teams to distribute management responsibilities.

Administrators can help manage:

* Users
* Workbooks
* Quizzes
* Permissions
* Study groups
* Analytics
* System-level activities

Administrator privileges can be controlled through the permission system.

---

### 6. Advanced Analytics and Summary Statistics

The system does more than simply record quiz scores. It analyzes user activity and generates meaningful statistics.

Examples include:

* Leaderboards
* Average quiz completion time
* Average score
* Accuracy
* Completion rate
* Quiz participation
* User consistency
* Performance across quizzes
* Performance across workbooks
* Individual statistics
* Group statistics
* Progress over time

These analytics help users understand not only **who scored highest**, but also **how users are learning and participating**.

---

### 7. Customizable Ranking System

The leaderboard does not rely on a single fixed ranking formula.

Administrators or workbook creators can define the criteria used to rank participants.

#### Accuracy-Based Ranking

Users with the highest percentage of correct answers rank higher.

#### Speed-Based Ranking

Users who achieve high scores in the shortest amount of time rank higher.

#### Consistency-Based Ranking

Users who consistently perform well across multiple quizzes receive higher rankings.

#### Balanced Ranking

Accuracy, speed, consistency, and participation can be combined into a single ranking score.

For example:

```text
Ranking Score =
    50% Accuracy
  + 30% Consistency
  + 20% Speed
```

The weights can be customized according to the requirements of the workbook or study group.

---

### 8. On-Demand Dashboards

The platform can generate dashboards **when needed**, rather than requiring a permanent dashboard for every dataset.

Dashboards can be generated according to different criteria, such as:

* A specific workbook
* A specific quiz
* A specific user
* A study group
* A specific time period
* Overall system performance
* Ranking criteria
* Participation statistics

This allows administrators and users to explore their data without being overwhelmed by unnecessary information.

---

### 9. Data Export

Study and quiz data can be exported for further analysis.

The platform supports exporting datasets in:

* **CSV**
* **Parquet**

This makes the system useful not only for Telegram-based interaction but also for external data analysis, research, reporting, and data engineering workflows.

Exported data can be processed using tools such as:

* Python
* Pandas
* Apache Spark
* Power BI
* Tableau
* Other analytics platforms

---

### 10. Workbook-Level Analytics

Because quizzes are grouped into workbooks, the system can analyze performance at multiple levels.

```text
User
  ↓
Quiz
  ↓
Workbook
  ↓
Study Group
  ↓
Overall System
```

This allows administrators to answer questions such as:

* Which quiz has the highest failure rate?
* Which workbook has the highest participation?
* Who is the most consistent participant?
* What is the average completion time for a workbook?
* How does a user's performance change across quizzes?
* Which participants consistently perform well?
* Which quizzes require additional study?
* How does performance change over time?

---

## Example Workflow

### 1. Create a Workbook

A Bible-study leader creates a workbook called:

> **Book of Romans Study**

### 2. Add Quizzes

The leader adds multiple quizzes covering different chapters and topics.

### 3. Share the Workbook

The leader shares the workbook with a study group through Telegram.

### 4. Assign Permissions

Some users receive viewing permissions, while others receive editing or administrative permissions.

### 5. Participants Complete Quizzes

Users take quizzes directly through Telegram.

### 6. Collect Results

The system automatically records relevant quiz information such as:

* Scores
* Correct and incorrect answers
* Completion time
* Participation
* Quiz attempts
* Workbook progress

### 7. Analyze Performance

The system calculates statistics such as:

* Accuracy
* Speed
* Consistency
* Participation
* Rankings
* Average completion time

### 8. Generate a Dashboard

The administrator requests a dashboard for the workbook, and the platform generates the relevant visualizations and statistics.

### 9. Export the Data

If further analysis is required, the administrator exports the workbook's dataset as **CSV or Parquet**.

---

## Core Design Principles

### Collaboration

Users should be able to work together on Bible-study material without unnecessary coupling.

### Flexibility

Workbooks, quizzes, permissions, rankings, and dashboards should be configurable rather than hard-coded.

### Data-Driven Study

Quiz results should become useful information rather than simply disappearing after a quiz is completed.

### Scalability

The system should support multiple:

* Users
* Administrators
* Workbooks
* Quizzes
* Study groups
* Concurrent collaborations

### Telegram-Native Experience

Users should be able to perform the majority of their study activities directly through Telegram.


---

```
```
