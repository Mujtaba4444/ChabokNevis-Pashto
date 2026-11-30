<div align="center">

# ChabokNevis Pashto (چابک‌نويس پښتو)

**Offline Pashto Typing Tutor for Windows**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![PySide6](https://img.shields.io/badge/PySide6-6.x-green.svg)](https://pypi.org/project/PySide6/)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)](https://microsoft.com/windows)
[![Version](https://img.shields.io/badge/Version-1.0.0-blue.svg)](https://github.com/Mujtaba4444/ChabokNevis-Pashto/releases/latest)
[![Offline](https://img.shields.io/badge/Internet-Not%20Required-success.svg)](#privacy)

**Learn Pashto Typing. Improve Your Speed. Build Accuracy.**

</div>

---

## Overview

**ChabokNevis Pashto** (چابک‌نويس پښتو) is a free, offline desktop typing tutor designed to help users learn and improve their Pashto typing skills on Windows.

Built with Python and PySide6, ChabokNevis provides a structured learning experience ranging from beginner to advanced typing exercises. It combines interactive lessons, free practice, timed speed tests, a virtual keyboard, real-time typing feedback, and progress tracking in one desktop application.

The application supports three interface languages:

- Pashto
- Afghan Dari
- English

Pashto and Dari interfaces support right-to-left (RTL) text direction, while English uses left-to-right (LTR) layout.

---

## Download

**Latest Release: v1.0.0**

<div align="center">

### [⬇️ Download ChabokNevis Pashto v1.0.0 — Windows Installer](https://github.com/Mujtaba4444/ChabokNevis-Pashto/releases/latest/download/ChabokNevis-Pashto-Setup-1.0.0.exe)

[View All Releases](https://github.com/Mujtaba4444/ChabokNevis-Pashto/releases)

</div>

### System Requirements

- Windows 10 or later.
- 64-bit Windows operating system.
- No separate Python installation required.

**Installation:** Download `ChabokNevis-Pashto-Setup-1.0.0.exe`, run it, and follow the installation instructions.

---

## Key Features

| Feature | Description |
|---|---|
| **Structured Lessons** | 37 typing lessons organized across four learning levels. |
| **Free Practice** | Practice with characters, words, sentences, paragraphs, and other available text exercises. |
| **Speed Tests** | Timed typing tests to measure typing speed and accuracy. |
| **Virtual Keyboard** | Interactive on-screen keyboard with key highlighting and finger guidance. |
| **Real-time Feedback** | Green indicates correct characters; red indicates incorrect characters. |
| **Progress Tracking** | Track typing activity, performance, and learning progress. |
| **Keyboard Sounds** | Mechanical keyboard sound effects with volume control. |
| **Multilingual Interface** | Pashto, Afghan Dari, and English. |
| **RTL Support** | Right-to-left interface support for Pashto and Dari. |
| **Light & Dark Themes** | Switch between light and dark application themes. |
| **Customizable Settings** | Configure application preferences and typing experience. |
| **Fully Offline** | No internet connection required for normal application use. All user data is stored locally using SQLite. |
| **No Advertisements** | A clean experience without advertisements. |

---

## Screenshots

Application screenshots will be added here.

<!-- Add screenshots to the screenshots/ directory and uncomment these examples. -->

<!--
### Dashboard
![Dashboard](screenshots/dashboard.png)

### Learning Mode
![Learning Mode](screenshots/learn.png)

### Free Practice
![Free Practice](screenshots/practice.png)

### Speed Test
![Speed Test](screenshots/speed-test.png)

### Virtual Keyboard
![Virtual Keyboard](screenshots/virtual-keyboard.png)

### Statistics
![Statistics](screenshots/statistics.png)

### Settings — Light Theme
![Light Theme](screenshots/settings-light.png)

### Settings — Dark Theme
![Dark Theme](screenshots/settings-dark.png)
-->

---

## Learning System

ChabokNevis Pashto includes 37 structured typing lessons organized into four learning levels.

| Level | Lessons |
|---|---:|
| Level 1 | 14 |
| Level 2 | 8 |
| Level 3 | 6 |
| Level 4 | 9 |
| **Total** | **37** |

The lessons provide a progressive learning path, helping users develop keyboard familiarity and improve their typing skills.

---

## Typing Modes

### 1. Learning Mode

Follow structured lessons and gradually improve your Pashto typing ability.

### 2. Free Practice

Practice typing using available exercise categories, including:

- Characters
- Words
- Sentences
- Paragraphs
- Literature and other practice content

### 3. Speed Test

Measure your typing performance through timed typing tests.

Speed tests help users evaluate their typing speed and accuracy and monitor their improvement over time.

### 4. Virtual Keyboard

Use the interactive on-screen keyboard to become familiar with the Pashto keyboard layout.

The virtual keyboard provides visual key highlighting and finger guidance to support proper typing technique.

---

## Real-Time Typing Feedback

ChabokNevis provides immediate visual feedback while typing:

- **Green:** Correct characters.
- **Red:** Incorrect characters.
- **Highlight:** Current typing position.

This helps users identify mistakes and improve typing accuracy.

---

## Keyboard Sound Effects

The application includes mechanical keyboard sound effects to provide a more engaging typing experience.

Users can adjust the sound volume through the application settings.

---

## Languages and Interface

ChabokNevis Pashto supports three interface languages.

| Language | Language Code | Layout Direction |
|---|---|---|
| Pashto | `ps` | RTL |
| Afghan Dari | `fa_AF` | RTL |
| English | `en` | LTR |

The interface automatically adapts its text direction and layout according to the selected language.

---

## Themes and Customization

ChabokNevis supports:

- Light Theme
- Dark Theme
- Language selection
- Application preferences
- Typing experience settings
- Keyboard sound volume control

---

## Privacy

ChabokNevis Pashto is designed with offline functionality and local data storage.

- No account or registration required.
- No internet connection required for normal application use.
- No advertisements.
- User progress is stored locally.
- Application data is stored using SQLite.
- User progress and database files are preserved when the application is uninstalled.

Your typing activity and progress remain on your computer.

---

## Technologies

| Technology | Purpose |
|---|---|
| **Python** | Core programming language |
| **PySide6** | Desktop graphical user interface |
| **Qt 6** | UI framework |
| **SQLite** | Local database |
| **PyInstaller** | Windows application packaging |
| **Inno Setup** | Windows installer creation |
| **pytest** | Automated testing |

---

## Installation

### Windows Installer (Recommended)

1. Visit the [ChabokNevis Pashto Releases](https://github.com/Mujtaba4444/ChabokNevis-Pashto/releases) page.
2. Download the latest Windows installer.
3. Run the downloaded `.exe` file.
4. Follow the installation instructions.
5. Launch ChabokNevis Pashto from the Start Menu.

No separate Python installation is required.

### Windows SmartScreen Notice

Windows SmartScreen may display a warning when running the installer because the application is not signed with a commercial code-signing certificate.

If you downloaded the installer from the official ChabokNevis Pashto GitHub Releases page, verify the file name and source before proceeding.

For a new application, this warning can occur because Windows has limited reputation information about the installer.

---

## Development

### Prerequisites

- Windows 10 or later (64-bit).
- Python 3.10 or later.
- Git.

### Run from Source

**1. Clone the repository:**

```bash
git clone https://github.com/Mujtaba4444/ChabokNevis-Pashto.git
cd ChabokNevis-Pashto
```

**2. Create a virtual environment:**

```bash
python -m venv .venv
```

**3. Activate the environment:**

```powershell
.venv\Scripts\activate
```

**4. Install dependencies:**

```bash
pip install -r requirements.txt
```

**5. Run the application:**

```bash
python main.py
```

### Run Tests

Execute the automated test suite:

```powershell
python -m pytest -q
```

### Validate Lesson Content

Run the content validation tool:

```powershell
python tools/lint_content.py
```

### Build for Windows

The repository includes an automated Windows build script:

```powershell
packaging\build_windows.bat
```

The script runs project validation and builds the Windows application and installer when the required packaging tools are available.

---

## Project Structure

```text
ChabokNevis Pashto/
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── app/
│   ├── core/
│   ├── database/
│   ├── engine/
│   │
│   ├── i18n/
│   │   └── locales/
│   │       ├── en.json
│   │       ├── fa_AF.json
│   │       └── ps.json
│   │
│   ├── resources/
│   │   ├── fonts/
│   │   ├── icons/
│   │   ├── images/
│   │   └── sounds/
│   │
│   ├── services/
│   └── ui/
│
├── content/
│   └── pashto/
│       └── lessons.json
│
├── packaging/
│   ├── build_windows.bat
│   ├── installer.iss
│   └── pashtotype.spec
│
├── tests/
│
└── tools/
    └── lint_content.py
```

---

## Contributing

Contributions, suggestions, and improvements are welcome.

In particular, native Pashto speakers are encouraged to help review and improve lesson content, spelling, and typing exercises.

### How to Contribute

**1. Fork the repository.**

**2. Create a feature branch:**

```bash
git checkout -b feature/your-feature
```

**3. Commit your changes:**

```bash
git commit -m "Describe your changes"
```

**4. Push your branch:**

```bash
git push origin feature/your-feature
```

**5. Open a Pull Request.**

### Contribution Guidelines

- Follow PEP 8 guidelines.
- Use type hints where appropriate.
- Add tests for new functionality.
- Keep translations consistent across all three languages.
- Preserve correct Pashto spelling and orthography.
- Update documentation when adding new features.

---

## Developer

**Mohammad Mujtaba Mohammadi**

- GitHub: [@Mujtaba4444](https://github.com/Mujtaba4444)
- Repository: [ChabokNevis Pashto](https://github.com/Mujtaba4444/ChabokNevis-Pashto)

---

## Acknowledgments

- The Python community.
- The Qt and PySide6 development teams.
- The Pashto-speaking community.
- Everyone contributing to Pashto language technology and digital education.

---

<div align="center">

**Built with ❤️ for Pashto language learners.**

**ChabokNevis Pashto — چابک‌نويس پښتو**

</div>