APP_NAME = "ChabokNevis Pashto"
APP_VERSION = "1.0.0"
APP_ID = "ChabokNevis.PashtoType"
DB_FILENAME = "pashtotype.db"      # lives in %APPDATA%\PashtoType\
CONTENT_ID = "pashto"              # folder under content/ holding lessons and practice texts

DEFAULT_LANGUAGE = "ps"            # Pashto is the primary interface language (English is the secondary one)

LEVELS = {1: "Beginner", 2: "Intermediate", 3: "Advanced"}
LESSON_PASS_ACCURACY = 80.0  # % needed to complete a lesson

SPEED_TEST_DURATIONS = [(30, "30 seconds"), (60, "1 minute"), (180, "3 minutes"), (300, "5 minutes")]

NAV_ITEMS = [
    ("dashboard", "Dashboard"),
    ("learn", "Learn"),
    ("practice", "Practice"),
    ("speed_test", "Speed Test"),
    ("games", "Games"),
    ("statistics", "Statistics"),
    ("settings", "Settings"),
    ("about", "About"),
]

DEFAULT_SETTINGS = {
    "keyboard_layout": "pashto_afghanistan",
    "theme": "light",
    "font_family": "",          # "" = automatic: first installed font that covers every Pashto letter
    "font_size": 22,
    "sound": True,
    "sound_volume": 75,         # 0-100, default 75%
    "sound_index": 0,           # selected wrong-character sound (0-5)
    "show_keyboard": True,
    "strict_mode": False,       # strict = exact characters (layout training)
    "input_mode": "physical",   # "physical": read keys by position (any Windows layout) | "os": use the Windows layout's characters
    "show_altgr": False,        # print AltGr characters on the virtual keyboard
    "show_hands": True,         # draw the hands on the virtual keyboard
    "show_hint": True,          # "next key / finger" line under the text
    "stop_on_error": False,     # a wrong key does not advance; the right key must be pressed
    "sound_errors": True,       # (only when sound is on) tone on a mistake
    "sound_complete": True,     # (only when sound is on) tone when a lesson / test ends
    "daily_goal_minutes": 10,
    "ui_language": DEFAULT_LANGUAGE,
}
