"""YAMNet 소리 클래스를 생활 알림 항목(중요도, 표시할 방)으로 묶는 매핑표.

클래스 이름은 MediaPipe yamnet.tflite 에 들어 있는 yamnet_label_list.txt 의
표기를 그대로 써야 한다. (예: 'Kettle whistle' 은 YAMNet 에 없어서 'Whistle' 을 쓴다.)
"""

EMERGENCY = 3  # 긴급
IMPORTANT = 2  # 중요
LIFE = 1       # 생활

LEVEL_NAME = {EMERGENCY: "emergency", IMPORTANT: "important", LIFE: "life"}
LEVEL_KO = {EMERGENCY: "긴급", IMPORTANT: "중요", LIFE: "생활"}

# Minecraft 집 모형의 방. 'all' 은 집 전체.
ROOMS = {
    "entrance": "현관",
    "living": "거실",
    "kitchen": "주방",
    "bedroom": "침실",
    "all": "집 전체",
}

# key: Mobius 와 Minecraft 에서 쓰는 소리 이름
SOUNDS = {
    "fire_alarm": {
        "ko": "화재경보", "en": "FIRE ALARM", "level": EMERGENCY, "room": "all",
        "classes": ["Smoke detector, smoke alarm", "Fire alarm"],
        # 벨이 계속 울리는 화재경보는 YAMNet 이 Alarm, Telephone, Ringtone 으로 분류한다 (실기기 녹음 확인).
        # Alarm 은 초인종 사이, 전화벨에서도 잠깐씩 나오므로 여러 번 이어질 때만 화재경보로 본다.
        "sustained_classes": ["Alarm"],
    },
    "glass_break": {
        "ko": "유리 깨짐", "en": "GLASS BREAK", "level": EMERGENCY, "room": "living",
        "classes": ["Shatter"],
    },
    "doorbell": {
        "ko": "초인종", "en": "DOORBELL", "level": IMPORTANT, "room": "entrance",
        "classes": ["Doorbell", "Ding-dong"],
    },
    "knock": {
        "ko": "노크", "en": "KNOCK", "level": IMPORTANT, "room": "entrance",
        "classes": ["Knock"],
    },
    "baby_cry": {
        "ko": "아기 울음", "en": "BABY CRY", "level": IMPORTANT, "room": "bedroom",
        "classes": ["Baby cry, infant cry"],
    },
    "phone": {
        "ko": "전화벨", "en": "PHONE", "level": IMPORTANT, "room": "living",
        "classes": ["Telephone bell ringing", "Ringtone"],
    },
    "kettle": {
        "ko": "주전자", "en": "KETTLE", "level": LIFE, "room": "kitchen",
        "classes": ["Whistle", "Steam whistle", "Boiling"],
    },
    "microwave": {
        "ko": "전자레인지", "en": "MICROWAVE", "level": LIFE, "room": "kitchen",
        "classes": ["Microwave oven"],
    },
    "beep": {
        "ko": "가전 알림음", "en": "APPLIANCE BEEP", "level": LIFE, "room": "living",
        "classes": ["Beep, bleep"],
    },
    "water_tap": {
        "ko": "물 틀어둠", "en": "WATER TAP", "level": LIFE, "room": "kitchen",
        "classes": ["Water tap, faucet"],
    },
}

# YAMNet 클래스 이름 -> 소리 key
CLASS_TO_KEY = {c: key for key, info in SOUNDS.items() for c in info["classes"]}

# 이어질 때만 인정하는 YAMNet 클래스 이름 -> 소리 key
SUSTAINED_TO_KEY = {c: key for key, info in SOUNDS.items() for c in info.get("sustained_classes", [])}
