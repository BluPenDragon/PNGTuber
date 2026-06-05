import tkinter as tk
from tkinter import filedialog
import pygame
import sounddevice as sd
import numpy as np
import json
import time
import keyboard
import os
import sys


DEFAULT_CONFIG = {
    "idle_image": "images/image1.png",
    "talking_image": "images/image2.png",
    "audio_threshold": 0.02,
    "hold_time": 0.15,
    "emote_duration": 3,
    "reload_hotkey": "ctrl+shift+r",
    "emotes": {
        "num 1": "images/image1.png",
        "num 2": "images/image2.png",
        "num 3": "images/image3.png",
        "num 4": "images/image4.png",
        "num 5": "images/image5.png",
        "num 6": "images/image6.png"
    }
}

# -------------------------
# BASE PATH (EXE SAFE)
# -------------------------
BASE_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))

def fix_path(p):
    return os.path.join(BASE_DIR, p)

# -------------------------
# FIRST TIME SETUP
# -------------------------
def first_time_setup():
    os.makedirs(fix_path("images"), exist_ok=True)

    config_path = fix_path("config.json")

    if not os.path.exists(config_path):
        with open(config_path, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=4)
        print("Created default config.json")

    # ensure images exist as placeholders
    for i in range(1, 7):
        img_path = fix_path(f"images/image{i}.png")
        if not os.path.exists(img_path):
            pygame.init()
            surf = pygame.Surface((400, 400))
            surf.fill((50, 50, 50))
            pygame.image.save(surf, img_path)
            pygame.quit()

    print("First-time setup complete")

# -------------------------
# CONFIG
# -------------------------
def load_config():
    global config
    with open(fix_path("config.json"), "r") as f:
        config = json.load(f)

first_time_setup()
load_config()

# -------------------------
# CONSTANTS
# -------------------------
EMOTE_SLOTS = 6

# -------------------------
# STATE
# -------------------------
current_volume = 0.0
last_sound_time = 0

current_emote = None
emote_end_time = 0

hotkey_refs = {}
emote_images = {}

idle_img = None
talk_img = None

# -------------------------
# AUDIO
# -------------------------
def audio_callback(indata, frames, time_info, status):
    global current_volume
    current_volume = np.sqrt(np.mean(indata ** 2))

stream = sd.InputStream(callback=audio_callback)
stream.start()

# -------------------------
# EMOTES
# -------------------------
def trigger_emote(img):
    global current_emote, emote_end_time
    current_emote = img
    emote_end_time = time.time() + config["emote_duration"]

# -------------------------
# HOTKEYS
# -------------------------
def clear_hotkeys():
    for ref in hotkey_refs.values():
        keyboard.remove_hotkey(ref)
    hotkey_refs.clear()

def setup_hotkeys():
    clear_hotkeys()

    for hotkey, img_path in config["emotes"].items():
        img = pygame.image.load(fix_path(img_path)).convert_alpha()
        emote_images[hotkey] = img

        ref = keyboard.add_hotkey(
            hotkey,
            lambda i=img: trigger_emote(i)
        )

        hotkey_refs[hotkey] = ref

    reload_key = config.get("reload_hotkey", "ctrl+shift+r")
    ref = keyboard.add_hotkey(reload_key, reload_config)
    hotkey_refs["reload"] = ref

# -------------------------
# FULL RELOAD (FIXED)
# -------------------------
def reload_config():
    global idle_img, talk_img

    load_config()
    setup_hotkeys()

    idle_raw = pygame.image.load(fix_path(config["idle_image"]))
    talk_raw = pygame.image.load(fix_path(config["talking_image"]))

    idle_img = idle_raw.convert_alpha()
    talk_img = talk_raw.convert_alpha()

    print("FULL RELOAD COMPLETE")

# -------------------------
# SETTINGS
# -------------------------
def upload_emote(slot, entry_widget):
    file_path = filedialog.askopenfilename(
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp")]
    )

    if not file_path:
        return

    os.makedirs(fix_path("images"), exist_ok=True)

    dest_path = fix_path(f"images/image{slot}.png")

    img = pygame.image.load(file_path)
    pygame.image.save(img, dest_path)

    entry_widget.delete(0, tk.END)
    entry_widget.insert(0, f"num {slot}")

    config["emotes"][f"num {slot}"] = f"images/image{slot}.png"

def open_settings():
    root2 = tk.Toplevel(root)
    root2.title("PNGTuber Settings")

    tk.Label(root2, text="Mic Threshold").pack()
    threshold_entry = tk.Entry(root2)
    threshold_entry.insert(0, str(config["audio_threshold"]))
    threshold_entry.pack()

    tk.Label(root2, text="Hold Time").pack()
    hold_entry = tk.Entry(root2)
    hold_entry.insert(0, str(config["hold_time"]))
    hold_entry.pack()

    tk.Label(root2, text="Reload Hotkey").pack()
    reload_entry = tk.Entry(root2)
    reload_entry.insert(0, config.get("reload_hotkey", "ctrl+shift+r"))
    reload_entry.pack()

    tk.Label(root2, text="Emotes").pack()

    emote_entries = {}

    for i in range(1, EMOTE_SLOTS + 1):
        frame = tk.Frame(root2)
        frame.pack()

        key = f"num {i}"

        tk.Label(frame, text=f"Slot {i}").pack(side="left")

        entry = tk.Entry(frame)
        entry.insert(0, key)
        entry.pack(side="left")

        emote_entries[key] = entry

        tk.Button(
            frame,
            text="Upload",
            command=lambda s=i, e=entry: upload_emote(s, e)
        ).pack(side="right")

    def save():
        config["audio_threshold"] = float(threshold_entry.get())
        config["hold_time"] = float(hold_entry.get())
        config["reload_hotkey"] = reload_entry.get()

        new_emotes = {}
        for old_key, entry in emote_entries.items():
            new_emotes[entry.get()] = config["emotes"].get(old_key, f"images/image1.png")

        config["emotes"] = new_emotes

        with open(fix_path("config.json"), "w") as f:
            json.dump(config, f, indent=4)

        reload_config()
        root2.destroy()

    tk.Button(root2, text="Save (Reload All)", command=save).pack()

# -------------------------
# MAIN WINDOW
# -------------------------
root = tk.Tk()
root.title("PNGTuber")

menubar = tk.Menu(root)

file_menu = tk.Menu(menubar, tearoff=0)
file_menu.add_command(label="Settings", command=open_settings)
file_menu.add_separator()
file_menu.add_command(label="Exit", command=root.quit)

menubar.add_cascade(label="File", menu=file_menu)
root.config(menu=menubar)

# -------------------------
# PYGAME EMBED
# -------------------------
frame = tk.Frame(root, width=500, height=500)
frame.pack()

os.environ['SDL_WINDOWID'] = str(frame.winfo_id())
os.environ['SDL_VIDEODRIVER'] = 'windib'

pygame.init()

idle_raw = pygame.image.load(fix_path(config["idle_image"]))
talk_raw = pygame.image.load(fix_path(config["talking_image"]))

width = max(idle_raw.get_width(), talk_raw.get_width())
height = max(idle_raw.get_height(), talk_raw.get_height())

screen = pygame.display.set_mode((width, height))

idle_img = idle_raw.convert_alpha()
talk_img = talk_raw.convert_alpha()

clock = pygame.time.Clock()

# -------------------------
# HOTKEY INIT
# -------------------------
setup_hotkeys()

# -------------------------
# LOOP
# -------------------------
def loop():
    global last_sound_time, current_emote

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            root.quit()

    if current_emote and time.time() > emote_end_time:
        current_emote = None

    if current_volume > config["audio_threshold"]:
        last_sound_time = time.time()

    talking = (time.time() - last_sound_time) < config["hold_time"]

    screen.fill((0, 0, 0))

    if current_emote:
        screen.blit(current_emote, (0, 0))
    else:
        if talking:
            screen.blit(talk_img, (0, 0))
        else:
            screen.blit(idle_img, (0, 0))

    pygame.display.flip()
    clock.tick(60)

    root.after(16, loop)

loop()
root.mainloop()

# -------------------------
# CLEANUP
# -------------------------
stream.stop()
stream.close()
pygame.quit()
keyboard.unhook_all()