# Royal Grooming & Spa 💈

A comprehensive salon and spa management system built with **Python and Django**, designed to simplify daily business operations, appointment scheduling, customer management, staff coordination, and payment tracking.

## ✨ Features

### Dashboard & Administration
- Centralized administrative dashboard.
- Business performance statistics.
- Appointment reports and analytics.
- CSV export for appointment reports.

### Appointment Management
- Online appointment booking.
- Appointment status management.
- Appointment calendar with day, week, and month views.
- Appointment rescheduling.
- Staff availability and scheduling.
- In-shop and home-service bookings.

### Customer Management
- Automatic customer registration during appointment booking.
- Customer directory with search and filters.
- Customer profiles.
- Appointment history and customer statistics.

### Staff Management
- Staff account creation and management.
- Role-based access control.
- Staff dashboards and workspaces.
- Temporary credentials and mandatory password changes.

### Services & Payments
- Service and category management.
- Payment tracking and status management.
- Transaction reference generation.
- Home-service pricing management.
- Payment records linked to appointments.

### Community & Notifications
- Customer reviews, suggestions, and complaints.
- Review approval and moderation.
- In-app notifications.
- Appointment and payment notifications.

## 🛠️ Technologies Used

- **Backend:** Python, Django
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite (development)
- **Version Control:** Git & GitHub

## 📁 Project Structure

```text
Royal-Grooming-and-Spa/
│
├── accounts/
├── admin_panel/
├── appointments/
├── community/
├── contact/
├── customers/
├── notifications/
├── payments/
├── salon/
│
├── static/
├── templates/
├── manage.py
├── requirements.txt
├── README.md
└── .gitignore
```

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Royal-Grooming-and-Spa.git
```

### 2. Navigate into the project

```bash
cd Royal-Grooming-and-Spa
```

### 3. Create a virtual environment

```bash
python3 -m venv env
```

### 4. Activate the virtual environment

**macOS / Linux:**

```bash
source env/bin/activate
```

**Windows:**

```bash
env\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Create an administrator account

```bash
python manage.py createsuperuser
```

### 8. Start the development server

```bash
python manage.py runserver 9000
```

Open your browser and visit:

```text
http://127.0.0.1:9000/
```

## 🔐 Environment Configuration

For security, configure sensitive settings using environment variables.

Do not commit secret keys, database credentials, email passwords, or API keys to GitHub.

## 🚀 Project Goals

Royal Grooming & Spa aims to provide a centralized digital solution for salon and spa businesses by improving appointment management, customer relationships, staff coordination, and operational efficiency.

## 📌 Project Status

Under active development.

## 👨‍💻 Developer

**Kingsley George**

Full-Stack Web Developer

- GitHub: [KingsleyGeorge16](https://github.com/KingsleyGeorge16)

---

⭐ If you find this project interesting, consider giving it a star!