import pygame
import sys
import csv
from array import array
from pathlib import Path

# Mono 16-bit sound, so the generated click plays correctly
pygame.mixer.pre_init(44100, -16, 1, 512, allowedchanges=0)
pygame.init()

WIDTH = 128
HEIGHT = 160
SCALE = 5

window = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
pygame.display.set_caption("Guitar Companion")

display = pygame.Surface((WIDTH, HEIGHT))

background = pygame.image.load("images/start_screen.png").convert()
background = pygame.transform.scale(background, (WIDTH, HEIGHT))

buttons = [
    pygame.Rect(25, 45, 78, 27),
    pygame.Rect(25, 80, 78, 27),
    pygame.Rect(25, 115, 78, 27)
]
back_button = pygame.Rect(4, 4, 30, 14)
play_button = pygame.Rect(44, 130, 40, 13)
pause_button = pygame.Rect(40, 142, 48, 12)

COUNTDOWN_MS = 3000
BEATS_PER_CHORD = 4
REPEATS = 4  # times the chord list is played before the song ends

difficulties = ["Easy", "Medium", "Hard"]
selected_button = 0
selected_song = 0
current_screen = "welcome"
song = []
artist = []
cover = []
cover_cache = {}
bpm = []
chords = []
play_start = 0
last_beat = -1
paused_at = None
capo = []

# Each chord: fret for each string (low E to high e), then the finger to use.
# -1 means don't play that string, 0 means open.
CHORD_SHAPES = {
    "A": ((-1, 0, 2, 2, 2, 0), (0, 0, 1, 2, 3, 0)),
    "A7": ((-1, 0, 2, 0, 2, 0), (0, 0, 2, 0, 3, 0)),
    "Am": ((-1, 0, 2, 2, 1, 0), (0, 0, 2, 3, 1, 0)),
    "Am7": ((-1, 0, 2, 0, 1, 0), (0, 0, 2, 0, 1, 0)),
    "B": ((-1, 2, 4, 4, 4, 2), (0, 1, 2, 3, 4, 1)),
    "B7": ((-1, 2, 1, 2, 0, 2), (0, 2, 1, 3, 0, 4)),
    "Bb": ((-1, 1, 3, 3, 3, 1), (0, 1, 2, 3, 4, 1)),
    "Bm": ((-1, 2, 4, 4, 3, 2), (0, 1, 3, 4, 2, 1)),
    "C": ((-1, 3, 2, 0, 1, 0), (0, 3, 2, 0, 1, 0)),
    "C#m": ((-1, 4, 6, 6, 5, 4), (0, 1, 3, 4, 2, 1)),
    "Cadd9": ((-1, 3, 2, 0, 3, 3), (0, 2, 1, 0, 3, 4)),
    "Cm": ((-1, 3, 5, 5, 4, 3), (0, 1, 3, 4, 2, 1)),
    "Cmaj7": ((-1, 3, 2, 0, 0, 0), (0, 3, 2, 0, 0, 0)),
    "D": ((-1, -1, 0, 2, 3, 2), (0, 0, 0, 1, 3, 2)),
    "D/F#": ((2, -1, 0, 2, 3, 2), (1, 0, 0, 2, 4, 3)),
    "D6add9": ((2, 0, 0, 2, 0, 0), (2, 0, 0, 3, 0, 0)),
    "Dm": ((-1, -1, 0, 2, 3, 1), (0, 0, 0, 2, 3, 1)),
    "Dsus4": ((-1, -1, 0, 2, 3, 3), (0, 0, 0, 1, 3, 4)),
    "E": ((0, 2, 2, 1, 0, 0), (0, 2, 3, 1, 0, 0)),
    "E7": ((0, 2, 0, 1, 0, 0), (0, 2, 0, 1, 0, 0)),
    "Em": ((0, 2, 2, 0, 0, 0), (0, 2, 3, 0, 0, 0)),
    "Em7": ((0, 2, 2, 0, 3, 0), (0, 2, 3, 0, 4, 0)),
    "F": ((1, 3, 3, 2, 1, 1), (1, 3, 4, 2, 1, 1)),
    "F#": ((2, 4, 4, 3, 2, 2), (1, 3, 4, 2, 1, 1)),
    "F#m": ((2, 4, 4, 2, 2, 2), (1, 3, 4, 1, 1, 1)),
    "G": ((3, 2, 0, 0, 0, 3), (2, 1, 0, 0, 0, 3)),
}

font = pygame.font.Font(None, 16)
small_font = pygame.font.Font(None, 14)
big_font = pygame.font.Font(None, 24)
tiny_font = pygame.font.Font(None, 11)
GOLD = (212, 175, 106)
CREAM = (236, 230, 214)

GREEN = (112, 133, 83)
WHITE = (255, 255, 255)
BG = (20, 24, 22)
CARD = (36, 43, 39)
MUTED = (150, 160, 152)

clock = pygame.time.Clock()


def make_click(frequency):
    """Build a short fading beep, so no sound file is needed."""
    length = 1300  # about 0.03 seconds
    samples = array("h")
    for i in range(length):
        high = (i * frequency * 2 // 44100) % 2
        volume = int(9000 * (1 - i / length))
        samples.append(volume if high else -volume)
    return pygame.mixer.Sound(buffer=samples.tobytes())


accent_click = make_click(1500)  # first beat of each chord
normal_click = make_click(1000)


def get_data(difficulty):
    song_names = []
    artist_names = []
    cover_names = []
    bpm_values = []
    chord_lists = []
    capo_values = []
    with open('database/songs.csv') as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if row[4].strip().lower() == difficulty.lower():
                song_names.append(row[1])
                artist_names.append(row[2])
                cover_names.append(row[3])
                bpm_values.append(int(row[6]))
                chord_lists.append(row[7].split())
                capo_values.append(int(row[8]) if len(row) > 8 else 0)
    return song_names, artist_names, cover_names, bpm_values, chord_lists, capo_values


def welcome_screen():
    display.blit(background, (0, 0))
    pygame.draw.rect(
        display,
        GREEN,
        buttons[selected_button],
        width=2,
        border_radius=3
    )


def fit_text(text, text_font, max_width):
    """Shorten text with '...' if it is too wide for the screen."""
    if text_font.size(text)[0] <= max_width:
        return text
    while text and text_font.size(text + "...")[0] > max_width:
        text = text[:-1]
    return text + "..."


def draw_centred(text, y, colour=WHITE, text_font=font):
    surface = text_font.render(fit_text(text, text_font, WIDTH - 12), True, colour)
    display.blit(surface, surface.get_rect(center=(WIDTH // 2, y)))


def load_cover(filename):
    wanted = filename.strip().lower()
    for path in Path(__file__).parent.rglob("*"):
        if path.name.lower() == wanted:
            try:
                image = pygame.image.load(str(path)).convert_alpha()
                return pygame.transform.scale(image, (72, 72))
            except pygame.error as error:
                print("Can't open", path, error)
                return None
    print("Not found:", filename)
    return None


def draw_cover(filename):
    if filename not in cover_cache:
        cover_cache[filename] = load_cover(filename)
    image = cover_cache[filename]

    frame = pygame.Rect(0, 0, 52, 52)
    frame.center = (WIDTH // 2, 58)
    pygame.draw.rect(display, CARD, frame, border_radius=5)

    if image:
        display.blit(image, image.get_rect(center=frame.center))
    else:
        draw_centred("No cover", frame.centery, MUTED)


def draw_back_button():
    pygame.draw.rect(display, GREEN, back_button, border_radius=3)
    text = font.render("Back", True, WHITE)
    display.blit(text, text.get_rect(center=back_button.center))


def song_screen(song, artist, cover):
    display.fill(BG)
    draw_back_button()

    level = small_font.render(difficulties[selected_button], True, MUTED)
    display.blit(level, level.get_rect(midright=(WIDTH - 6, back_button.centery)))

    if not song:
        draw_centred("No songs found", 80)
        return

    draw_cover(cover[selected_song])
    draw_centred(song[selected_song], 94)
    draw_centred(artist[selected_song], 105, MUTED, small_font)

    pygame.draw.rect(display, GREEN, play_button, border_radius=4)
    pygame.draw.polygon(display, WHITE, [(52, 133), (52, 139), (57, 136)])
    label = small_font.render("Play", True, WHITE)
    display.blit(label, label.get_rect(center=(69, play_button.centery)))

    draw_centred(f"{selected_song + 1} / {len(song)}", 152, GREEN, small_font)


def start_song():
    global current_screen, play_start, last_beat, paused_at
    play_start = pygame.time.get_ticks()
    last_beat = -1
    paused_at = None
    current_screen = "play"


def toggle_pause():
    global play_start, paused_at
    if paused_at is None:
        paused_at = pygame.time.get_ticks()
    else:
        # Move the start time forward by however long we were paused
        play_start += pygame.time.get_ticks() - paused_at
        paused_at = None


def draw_metronome(beat):
    # Small metronome in the top right corner
    pygame.draw.polygon(display, CARD, [(112, 8), (118, 8), (123, 22), (107, 22)])
    tip_x = 115
    if beat >= 0:
        tip_x = 108 if beat % 2 == 0 else 122
    pygame.draw.line(display, GOLD, (115, 20), (tip_x, 4))
    pygame.draw.circle(display, CREAM, (tip_x, 5), 2)


def draw_chord(name):
    draw_centred(name, 49, CREAM, big_font)

    if name not in CHORD_SHAPES:
        draw_centred("No diagram", 90, MUTED, small_font)
        return

    frets, fingers = CHORD_SHAPES[name]
    left, top, string_gap, fret_gap = 39, 67, 10, 13

    # Start higher up the neck if the chord doesn't fit in the first 4 frets
    first_fret = 1
    if max(frets) > 4:
        first_fret = min(f for f in frets if f > 0)

    for row in range(5):
        y = top + row * fret_gap
        pygame.draw.line(display, MUTED, (left, y), (left + 50, y))
    for string in range(6):
        x = left + string * string_gap
        pygame.draw.line(display, MUTED, (x, top), (x, top + 4 * fret_gap))

    if first_fret == 1:
        pygame.draw.rect(display, CREAM, (left, top - 2, 51, 3))  # the nut
    else:
        label = tiny_font.render(f"{first_fret}fr", True, MUTED)
        display.blit(label, label.get_rect(midright=(left - 7, top + fret_gap // 2)))

    for string, (fret, finger) in enumerate(zip(frets, fingers)):
        x = left + string * string_gap
        if fret == -1:
            pygame.draw.line(display, MUTED, (x - 2, 59), (x + 2, 63))
            pygame.draw.line(display, MUTED, (x - 2, 63), (x + 2, 59))
        elif fret == 0:
            pygame.draw.circle(display, CREAM, (x, 61), 3, width=1)
        else:
            y = top + (fret - first_fret) * fret_gap + fret_gap // 2 + 1
            pygame.draw.circle(display, GOLD, (x, y), 5)
            number = tiny_font.render(str(finger), True, BG)
            display.blit(number, number.get_rect(center=(x, y)))


def get_strum_direction(beat, bpm_value):
    """
    Eight-note alternating down/up strumming over each four-beat bar.
    The direction changes every half beat, so the arrows are timed to the
    metronome speed. Returns (direction, active) for the current half-beat.
    """
    if beat < 0:
        return None, False

    half_beat_ms = 30000 / bpm_value
    elapsed = pygame.time.get_ticks() - play_start - COUNTDOWN_MS
    step = max(0, int(elapsed // half_beat_ms))
    return ("DOWN" if step % 2 == 0 else "UP"), True


def draw_strumming(beat, bpm_value, counting_down):
    # Dedicated panel keeps the strum cue visually separate from the chord.
    panel = pygame.Rect(8, 101, 112, 29)
    pygame.draw.rect(display, CARD, panel, border_radius=5)

    if counting_down or beat < 0:
        draw_centred("GET READY TO STRUM", 115, MUTED, tiny_font)
        return

    direction, active = get_strum_direction(beat, bpm_value)
    # A compact two-arrow guide; brighten the arrow due now.
    down_colour = GOLD if direction == "DOWN" else MUTED
    up_colour = GOLD if direction == "UP" else MUTED

    # Down arrow on the left
    pygame.draw.line(display, down_colour, (42, 107), (42, 119), 3)
    pygame.draw.polygon(display, down_colour, [(36, 115), (48, 115), (42, 122)])
    # Up arrow on the right
    pygame.draw.line(display, up_colour, (86, 119), (86, 107), 3)
    pygame.draw.polygon(display, up_colour, [(80, 111), (92, 111), (86, 104)])

    label = tiny_font.render("DOWN" if direction == "DOWN" else "UP", True, CREAM)
    display.blit(label, label.get_rect(center=(64, 125)))


def play_screen():
    global last_beat

    display.fill(BG)
    draw_back_button()
    draw_centred(song[selected_song], 27)

    fret = capo[selected_song]
    capo_text = f"Capo fret {fret}" if fret else "No capo"
    draw_centred(f"{capo_text}  |  {bpm[selected_song]} BPM", 37,
                 GOLD if fret else MUTED, small_font)

    progression = chords[selected_song]
    total_chords = len(progression) * REPEATS
    now = pygame.time.get_ticks() if paused_at is None else paused_at
    elapsed = now - play_start
    counting_down = elapsed < COUNTDOWN_MS

    beat = -1
    chord_number = 0
    if not counting_down:
        beat = int((elapsed - COUNTDOWN_MS) // (60000 / bpm[selected_song]))
        chord_number = beat // BEATS_PER_CHORD

    if chord_number >= total_chords:
        draw_metronome(-1)
        draw_centred("Song finished!", 80, CREAM)
        draw_centred("Enter to replay", 105, MUTED, small_font)
        return

    if beat >= 0 and beat != last_beat and paused_at is None:
        last_beat = beat
        if beat % BEATS_PER_CHORD == 0:
            accent_click.play()
        else:
            normal_click.play()

    draw_metronome(beat)
    draw_chord(progression[chord_number % len(progression)])
    draw_strumming(beat, bpm[selected_song], counting_down)

    if counting_down:
        seconds_left = (COUNTDOWN_MS - elapsed - 1) // 1000 + 1
        draw_centred(f"Starting in {seconds_left}", 137, GOLD)
    elif chord_number + 1 < total_chords:
        next_chord = progression[(chord_number + 1) % len(progression)]
        draw_centred(f"NEXT  {next_chord}", 137, MUTED, small_font)
    else:
        draw_centred("NEXT  END", 137, MUTED, small_font)

    pygame.draw.rect(display, CARD if paused_at is None else GREEN,
                     pause_button, border_radius=4)
    label = small_font.render("Pause" if paused_at is None else "Resume", True, CREAM)
    display.blit(label, label.get_rect(center=pause_button.center))

    # Progress through the whole song
    pygame.draw.rect(display, CARD, (10, 156, 108, 2))
    if not counting_down:
        done = min(108, int(108 * (chord_number + 1) / total_chords))
        pygame.draw.rect(display, GOLD, (10, 156, done, 2))


running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            position = (event.pos[0] // SCALE, event.pos[1] // SCALE)
            if current_screen == "songs" and back_button.collidepoint(position):
                current_screen = "welcome"
            elif current_screen == "songs" and song and play_button.collidepoint(position):
                start_song()
            elif current_screen == "play" and back_button.collidepoint(position):
                current_screen = "songs"
            elif current_screen == "play" and pause_button.collidepoint(position):
                toggle_pause()

        if event.type == pygame.KEYDOWN:

            if current_screen == "welcome":

                if event.key == pygame.K_DOWN:
                    selected_button = (selected_button + 1) % len(buttons)

                elif event.key == pygame.K_UP:
                    selected_button = (selected_button - 1) % len(buttons)

                elif event.key == pygame.K_RETURN:
                    difficulty = difficulties[selected_button]
                    print("Selected difficulty:", difficulty)
                    song, artist, cover, bpm, chords, capo = get_data(difficulty)
                    selected_song = 0
                    current_screen = "songs"

            elif current_screen == "songs":

                if event.key == pygame.K_BACKSPACE:
                    current_screen = "welcome"

                elif event.key == pygame.K_DOWN and song:
                    selected_song = (selected_song + 1) % len(song)

                elif event.key == pygame.K_UP and song:
                    selected_song = (selected_song - 1) % len(song)

                elif event.key == pygame.K_RETURN and song:
                    start_song()

            elif current_screen == "play":

                if event.key == pygame.K_BACKSPACE:
                    current_screen = "songs"

                elif event.key == pygame.K_RETURN:
                    start_song()

                elif event.key == pygame.K_SPACE:
                    toggle_pause()

            if event.key == pygame.K_ESCAPE:
                running = False

    if current_screen == "welcome":
        welcome_screen()

    elif current_screen == "songs":
        song_screen(song, artist, cover)

    elif current_screen == "play":
        play_screen()

    enlarged_display = pygame.transform.scale(
        display,
        (WIDTH * SCALE, HEIGHT * SCALE)
    )

    window.blit(enlarged_display, (0, 0))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()