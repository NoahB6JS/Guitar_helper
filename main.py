import pygame
import sys
import csv

pygame.init()

WIDTH = 128
HEIGHT = 160
SCALE = 5

window = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
pygame.display.set_caption("Guitar Companion")

display = pygame.Surface((WIDTH, HEIGHT))

background = pygame.image.load("images/start_screen.png").convert()
song_selection_screen = pygame.image.load("images/song_move.png").convert()

background = pygame.transform.scale(background, (WIDTH, HEIGHT))
song_selection_screen = pygame.transform.scale(song_selection_screen, (WIDTH, HEIGHT))

buttons = [
    pygame.Rect(25, 45, 78, 27),
    pygame.Rect(25, 80, 78, 27),
    pygame.Rect(25, 115, 78, 27)
]

difficulties = ["Easy", "Medium", "Hard"]
selected_button = 0
current_screen = "welcome"

font = pygame.font.Font(None, 16)

GREEN = (112, 133, 83)

clock = pygame.time.Clock()

####################SONGS AND ARTISTS

def get_data():
    artist_names = []
    song_names = []
    with open('database/songs.csv') as f:
        reader = csv.reader(f)
        header = next(reader) 
        for row in reader:
            artist_names.append(row[1])  
            song_names.append(row[2])
    return (song_names,artist_names)
song, artist = get_data()


def welcome_screen():

    display.blit(background, (0, 0))

    pygame.draw.rect(
        display,
        GREEN,
        buttons[selected_button],
        width=2,
        border_radius=3
    )


def song_screen(song,artist):
    
    current_screen_song = 0
    
    count = 0
    
    running =True
    while running:
        
        display.blit(song_selection_screen, (0, 0))
    
        song_text = font.render(song[count], True, (255, 255, 255))
        artist_text = font.render(song[count], True, (255, 255, 255))
    
        display.blit(song_text, (10, 50))
        display.blit(artist_text, (10, 50))
        
        
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_DOWN:
                        count +=1
                        
    
    
    
    
    


running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if current_screen == "welcome":

                if event.key == pygame.K_DOWN:
                    selected_button = (selected_button + 1) % len(buttons)

                elif event.key == pygame.K_UP:
                    selected_button = (selected_button - 1) % len(buttons)

                elif event.key == pygame.K_RETURN:
                    difficulty = difficulties[selected_button]
                    print("Selected difficulty:", difficulty)
                    current_screen = "songs"

            elif current_screen == "songs":

                if event.key == pygame.K_BACKSPACE:
                    current_screen = "welcome"

            if event.key == pygame.K_ESCAPE:
                running = False

    if current_screen == "welcome":
        welcome_screen()

    elif current_screen == "songs":
        song_screen(song, artist)

    enlarged_display = pygame.transform.scale(
        display,
        (WIDTH * SCALE, HEIGHT * SCALE)
    )

    window.blit(enlarged_display, (0, 0))

    pygame.display.flip()

    clock.tick(60)

pygame.quit()
sys.exit()


