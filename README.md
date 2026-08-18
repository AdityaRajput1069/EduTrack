# 📚 EduTrack

> A smart, web-based attendance management system built with Python and Flask to simplify student management and daily attendance tracking.

**🚧 Status:** Currently under development.

---

## ✨ Features

### 📊 Dashboard
- View total student statistics
- Track present and absent counts
- Calculate overall attendance percentage
- Monitor students with low attendance

### 👨‍🎓 Student Management
- Add new students
- Edit student information
- Delete students
- Manage roll numbers and email addresses
- Organize students by class and section

### 📅 Attendance Management
- Mark daily attendance
- Mark students as Present / Absent
- Store date-based attendance records
- Update previously recorded attendance

### 📈 Attendance Results
- View individual attendance statistics
- Track total attendance days
- View present and absent days
- Calculate attendance percentage

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| 🐍 **Python** | Backend programming |
| 🌐 **Flask** | Web framework |
| 🗄️ **SQLite** | Database |
| 🔄 **Jinja2** | Dynamic HTML rendering |
| 🧱 **HTML5** | Frontend structure |
| 🎨 **CSS3** | UI and styling |

---

## 📁 Project Structure

```text
EduTrack/
│
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── student.html
│   ├── edit_student.html
│   ├── attendance.html
│   └── attendance_results.html
│
└── static/
    └── style.css
