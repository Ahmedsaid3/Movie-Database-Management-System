# 🎬 CineArchive - Movie Database Management System

![Python](https://img.shields.io/badge/Python-3.x-blue)
![Flask](https://img.shields.io/badge/Framework-Flask-green)
![MySQL](https://img.shields.io/badge/Database-MySQL-orange)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

**CineArchive** is a comprehensive web-based movie database application designed to manage, analyze, and visualize cinema data. The system features a robust backend built with **Flask** and **MySQL**, adhering to **3rd Normal Form (3NF)** database standards.

It includes distinct interfaces for **Users** (to browse and favorite movies) and **Admins** (to manage data and view analytics).

## 🚀 Key Features

### 🔐 Security & Access Control
* **Role-Based Access Control (RBAC):** Secure authentication system separating 'Admin' and 'User' roles.
* **Data Integrity:** Restricted CRUD operations; only Admins can insert, update, or delete records.

### 📊 Analytics & Complex Queries
* **Dashboard:** Real-time visualization of data insights.
* **Complex SQL Aggregation:** Features advanced queries, such as identifying *"High-budget movies with the largest cast sizes"* using nested subqueries and joins across 4 tables.
* **Most Favorited Movies:** Analytics module to track user engagement.

### ⚡ Performance Optimization
* **Debounced Search:** The search bar implements JavaScript debouncing to minimize API calls and server load during typing.
* **Efficient Pagination:** Server-side pagination using SQL `LIMIT` and `OFFSET` for faster load times.

---

## 🛠️ Tech Stack

* **Backend:** Python, Flask
* **Database:** MySQL (using `mysql-connector-python`)
* **Frontend:** HTML5, CSS3, JavaScript (Vanilla)
* **Architecture:** MVC (Model-View-Controller) pattern

---

## 📂 Database Schema (ER Diagram)

The database is designed with **Strong Entities** (Film, Director, Country) and **Associative Entities** (Film_Actor, Film_Reviewer) to handle Many-to-Many relationships efficiently.

---

## ⚙️ Installation & Setup

Follow these steps to run the project locally.

### 1. Clone the Repository
```bash
git clone [https://github.com/](https://github.com/)[YOUR_USERNAME]/CineArchive.git
cd CineArchive

```

### 2. Create a Virtual Environment

It is recommended to use a virtual environment to manage dependencies.

```bash
# For Mac/Linux
python3 -m venv venv
source venv/bin/activate

# For Windows
python -m venv venv
venv\Scripts\activate

```

### 3. Install Dependencies

```bash
pip install -r requirements.txt

```

### 4. Database Setup
1.  Make sure you have **MySQL** installed and running.
2.  Create a new database named `movie_db`:
    ```sql
    CREATE DATABASE movie_db;
    ```
3.  Import the schema to create empty tables:
    ```bash
    mysql -u root -p movie_db < schema.sql
    ```
4.  **Populate the Database:**
    Run the data seeding script to parse the raw CSV dataset and fill the tables with normalized data (Films, Actors, Directors, etc.).
    ```bash
    python populate_db.py
    ```
    *(Note: Ensure that the raw dataset file, e.g., `movies.csv`, is present in the root directory before running this script.)*

```



### 5. Environment Configuration

Create a `.env` file in the root directory to store your database credentials. Do not hardcode passwords!

**File: `.env**`

```ini
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=movie_db
SECRET_KEY=your_random_secret_key

```

### 6. Run the Application

```bash
python app.py

```

Open your browser and navigate to: `http://127.0.0.1:5000`




