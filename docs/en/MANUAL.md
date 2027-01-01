<!-- original: es/MANUAL.md 195e3bd45fa64f9efd716024820293274bc9b452 -->
# Guyrapu, user manual

This is a translation of the Spanish original, made with artificial intelligence. If you find an error, report it at https://github.com/miguel-cinsfran/guyrapu/issues. See the [original in Spanish](../es/MANUAL.md).

Guyrapu reads the chat of YouTube and TikTok live streams aloud, and controls OBS Studio and Restream from the keyboard. It is designed for people who are blind or have low vision and stream, and it is tested with NVDA.

Version 3.0.0 beta 11 · Windows 10 and 11 · [News](CHANGELOG.md)

## Installation

Guyrapu opens from a folder, without installing anything or asking for administrator permissions. It reads the chat of live streams and controls OBS Studio and Restream from the keyboard.

1. Extract the ZIP to the folder you want.
2. Open `Guyrapu.exe`.

You need Windows 10 or 11, an internet connection and at least one Windows voice, which is added in *Settings, Time & language, Speech*. ElevenLabs is optional and requires your own account.

OBS Studio is needed to broadcast. If it is not on the computer, Guyrapu installs it: [Install OBS](#instalar-obs).

## Initial setup wizard

The *Initial setup wizard* prepares the basics to read the chat or broadcast. It opens only the first time, and later from *Initial setup wizard…*, in the *Help* menu.

The first step offers two paths. In *Recommended: Guyrapu chooses for you*, the wizard asks the minimum. In *Step by step*, it asks each thing. Any step can be skipped with *Skip*, and if you close the wizard, when you return it continues where it left off.

| Step | What it decides |
|---|---|
| *Usage* | Whether you only read the chat or also broadcast, and which path to follow. |
| *Accounts* | Whether you sign in to YouTube and TikTok, which lets you write in the chat and, on YouTube, moderate. |
| *Voice* | The voice that reads the chat, its speed and the recommended natural voice, which is installed with a button. |
| *Reading* | Whether the name is read and whether emojis and links are skipped, with a sample message to listen to. |
| *AI descriptions* | The provider, the model and the key. *Get key* opens the page where it is obtained and *Check key* tests it. |
| *Sounds and appearance* | The sound theme, the start sound, Guy, whether he plays on his own and the chat font size. |
| *Chat on video* | The chat appearance for the audience and its description. |
| *OBS and profiles* | What you use OBS for: broadcasting horizontally, vertically or recording. The profiles can be tested on the computer. |
| *Camera and microphone* | Whether you use camera and microphone, which are added to OBS. *Test microphone* says whether it receives sound. |
| *AI application* | Whether you allow an AI application on the computer to use Guyrapu. |
| *Summary* | What was chosen, what is missing and the keys to start. |

When it finishes, Guyrapu installs OBS if it is missing and prepares the chosen profiles, the microphone and the camera, without asking again. If something is left pending, such as the voice or an account, the *Summary* has a *Go to …* button that takes you to resolve it.

## The main window

The main window brings together the connection, the content and the player.

1. Type the link of a live stream or a video in *Link or ID*.
2. Press *Connect*.

When you open Guyrapu, the focus is in *Link or ID*. The *Recent items* list shows the live streams you have already opened.

| Key | Action |
|---|---|
| `Enter` | Open the live stream. |
| `Delete` | Remove it from the history. |

With a live stream connected, the window starts with its title, with *Disconnect* next to it. *Link or ID* stays in the Tab order to read or copy it, and to change it you have to disconnect.

The window has four regions: *Connection*, *Content*, *Player* and *Sections*, which is the column on the left. `F6` and `Shift+F6` move from one to another and announce their name. Without a connection only *Connection* and *Sections* are there. In *Content* are the *Live chat*, *Comments* and *Information* tabs.

*Music* and the *OBS panel* can stay open while you use the main window: `Alt+Tab` switches from one to the other. All windows remember their size and place.

The light or dark appearance is the one Windows has. If you change it, Guyrapu takes it when it opens again. With a contrast theme, it uses the colors of that theme.

### The column

The column on the left shows Guy, the live stream status and the voice in use. Below it has the *Search*, *Music*, *OBS*, *Interaction*, *Downloads*, *Artificial intelligence*, *Preferences* and *Menu* buttons; *Menu* opens all the menus of the application.

Another row of buttons controls the voice: mute reading, pause it, and lower or raise the volume. They do the same as `F4`, `F5`, `F11` and `F12`.

The whole column is a single Tab stop. Inside it, the arrows move from one button to another and `Enter` activates it.

### The menu bar

The menu bar is hidden. It appears when you press `Alt` or `F10`, and hides again when you leave it. To keep it visible, use this option in *Preferences*, *Interface* category:

| Option | What it does | Default |
|---|---|---|
| *Always show the menu bar* | Keeps the bar visible. The *Menu* button disappears from the column. | Cleared |

### Guy

Guy is Guyrapu's bellbird and lives in the column. With his posture he shows whether the live stream is disconnected, reading the chat, paused or on air. He also reacts to gifts, followers and completed goals.

He sings and moves on his own when it does not bother, and never plays on his own while you broadcast or record. His options are in *Preferences*, *Guy* category:

| Option | What it does | Default |
|---|---|---|
| *Show Guy* | Shows Guy in the column. | Selected |
| *Movements:* | *On his own and when activated*, *Only when activated* or *None*. | *On his own and when activated* |
| *Sounds:* | *On his own and when activated*, *Only when activated* or *None*. | *On his own and when activated* |
| *Announce what he does on his own* | The screen reader says what he does. | Cleared |
| *Ambient sound of the hills* | Plays a background of hills with birds. | Cleared |
| *Ambient volume:* | Volume of that background, from 0 to 100. | 50 |

### Search in Guyrapu

*Search Guyrapu…* finds any command or option by its name. It is in the *Tools* menu, in the *Search* button of the column and in `Ctrl+Shift+B`.

1. Type a few letters of the command or option.
2. Choose a result with the arrows, or with `Page Up` and `Page Down`.
3. Press `Enter`: it runs the command or opens the option in *Preferences*.

With the field empty, the list shows recently used items, and `Delete` removes the chosen item from it. If a command is not available, the panel says so and stays open.

## Recent notifications

*Recent notifications* shows the latest Guyrapu notifications since the app
was opened, with their time, newest first. Open it from the *Tools* menu or
press `Ctrl+Shift+N`.

1. Select a notification in the list to see its full text.
2. Press *Copy* or `Ctrl+C` to copy the text.

Copy announces *Notification copied* and does not add that notification to
the list. Guyrapu remembers up to fifty notifications, even when
*Show notifications on screen* is not checked. They are not saved to disk and
are lost when the app closes.

## Basics

All the lists, dialogs and notices in Guyrapu work the same way. What follows applies in any window.

### Lists

In lists, the arrows move through the items and a sound plays when you reach the beginning or the end. When you type, the focus goes to the first item that starts with those letters. In multiple-selection lists, `Shift` with the arrows extends the selection, `Ctrl+Space` adds or removes the current row and `Ctrl+A` selects all.

The context menu opens with `Shift+F10`, with the Applications key or with the right mouse button on an item. It shows only what is useful for the chosen item, with the key of each action, and leaves delete at the end. If several are chosen, the actions for one only say *Choose one*.

Some windows have the *More actions* button, which opens the same actions as the context menu that do not have their own button. An empty list says what appears in it and how to add the first item.

### Dialogs

`Esc` closes the dialog or the open window. When a window opens, the focus is on the first useful control, and `F1` opens the manual at the section for the open window.

### Access keys

Many buttons and fields have an access key: `Alt` with that letter takes you to them. The letters are underlined when you press `Alt`.

### Loading and waiting

Controls that are loading or waiting stay in the Tab order and say their status, and while they last a wait sound plays. When they finish, a done or error sound plays. OBS actions without a connection stay in the Tab order, say «no connection with OBS» and warn when you press them.

### Notices

What the screen reader says when an action finishes is also shown for a few seconds in the window, without moving the focus. With the mouse over it, the notice stays, and a click closes it. It is decided in *Preferences*, *General* category:

| Option | What it does | Default |
|---|---|---|
| *Show notifications on screen* | Shows the notices in the window for a few seconds. | Selected |

### Sounds

Sounds play by families: wait, done, error, on and off, disconnection and reconnection, and warning. Each one can be silenced separately in *Preferences*, *Sounds* category, and the detail is in «Voices and sounds».

## <a id="chat"></a>The chat

The chat reads the messages with the chosen voice and lets you moderate, translate and write. Each message sounds according to the author (channel owner, moderator, verified account or member) and the type (Super Chat, membership or TikTok gift). The voice reads payments with the name of the currency: «20000 guaranis».

YouTube Super Chats and stickers sound according to their amount, like TikTok gifts: small, medium or large. If the chat is interrupted on its own, the disconnection sound plays, and when it comes back, the reconnection sound plays.

| Option | What it does | Default |
|---|---|---|
| *Translate chat* | In *Chat* or in *Preferences*, *Reading*, translates and shows the original at the end. | Cleared |

The context menu of a message lets you copy it, mute its author for the session and assign them an alias. With the Google session, it also lets you put them in timeout or hide them from the channel. With the mouse, when you hover over a message a button with that menu appears, and long text is shown in full.

*Search chat…* (in the *Chat* menu) finds a text and jumps to the message.
*Chat participation…* counts messages per person, adds up gifts and Super Chats, sorts by gifts and saves a text summary.

| Key | Action |
|---|---|
| `Alt+B` | Search text. |
| `Alt+P` | View participation. |

On TikTok you cannot moderate from Guyrapu. Names written with decorative letters are read as plain text, and each follower is announced only once per live stream, even if the chat reconnects.

With a Restream profile that sends to YouTube and TikTok, both chats share the list and each row says its platform. When it starts, Guyrapu waits up to 3 minutes for the TikTok chat and warns once if it still cannot be read.

### Live events

TikTok events are joins, likes, followers, gifts, polls, goals and battles. In *Preferences*, *Live events* category, the *Events* list says how each one is announced, and *Alert* changes it.

| Option | What it does | Default |
|---|---|---|
| *Alert* | *Main voice and sound* and *Secondary voice and sound* play a sound and read with that voice; *Main voice without sound* and *Secondary voice without sound* read; *Sound only* plays a sound; *List only* neither plays a sound nor reads; *Off* does not appear. |  |
| *Group joins* and *Group likes* | Group what arrives one after another into one row. | Selected |
| *Notify the first join immediately* | Announces the first one; groups the ones that arrive during the wait. | Selected |
| *Each platform's own sound:* | *Always*, *Only with multiple chats* or *Never*. | *Only with multiple chats* |
| *Announce which platform each message has when there are multiple chats* | The voice says it. | Cleared |
| *Chat commands* | Commands and votes. | *List only* |

### Reading format

| Option | What it does | Default |
|---|---|---|
| *Reading format* | In *Preferences*, *Reading*, decides what is read: *Name and message*, *Message then name*, *Message only* or *Name only*. | *Name and message* |

### Filters

| Option | What it does | Default |
|---|---|---|
| *Message filter* | In the *Chat* menu, *All*, *Text only*, *Super Chats*, *Memberships*, *Alerts* or *Commands*. With *Commands*, only whoever requests a command, both when it arrives and when the filter changes. | *All* |

Words and users that are not read are in *Preferences*, *Filters*.

### Reading queue

In *Preferences*:

| Option | What it does | Default |
|---|---|---|
| *Queue strategy* | *Read all messages* or *Drop the oldest when they pile up*. | *Drop the oldest when they pile up* |
| *Maximum queue size:* | Maximum number waiting. | 15 |
| *Read only the name from this many queued messages:* | 0 turns it off. | 0 |

When the chat is full, the notice says the discarded messages are in the list; `F10` raises the voice speed to keep up.

### Alias

Changes how a name is read.

1. In the context menu, choose *Assign alias to <author>…*.
2. Type the alias or leave it empty to remove it.

It applies to previous messages; moderation still acts on the real account.

### Writing in the chat

The *Message* box comes after the chat list. To write on YouTube, the [Google session](#sesion-google) is needed, and to write on TikTok, the [TikTok session](#sesion-tiktok). If something is missing, the *Send* button says what it is. A message allows up to 200 characters on YouTube and 150 on TikTok.

With YouTube and TikTok connected, *Send to* chooses *All networks* or a single one. In the context menu of a message, *Reply to <author>* writes the mention in the box and chooses that person's network.

If a message cannot be sent, the text returns to the box to try it again. If TikTok accepts it but does not show it in the live stream chat, Guyrapu warns that others may not see it.

| Key | Action |
|---|---|
| `Enter` | Send the message. |
| `Shift+Enter` | Insert a line break. |

On a published video, *Comments* reads the comments and, with the Google session, lets you comment and reply. *Load more* and *Reload comments* can always be reached with `Tab` and say why they cannot be used. Without a session, *Reply…* always appears and says why it cannot be used.

## <a id="voces"></a>Voices and sounds

Guyrapu can read with Windows voices (SAPI 5 and OneCore), with Phonon, with Piper and with ElevenLabs, which requires an account. The engine and the voice are chosen in *Preferences*, *Voices* category, together with the speed, the volume and the pitch. *Test voice* plays a sample, and the secondary voice can use another engine. If the chosen engine does not work on the computer, that same page warns about it.

Phonon and Piper voices are installed from *Manage voices*, in the *Voice* menu or with its button in *Preferences*, *Voices* category, and appear there. With Phonon or Piper you also choose the audio output of the chat voice, for example headphones, so it does not go into the live stream.

If a local voice fails, or ElevenLabs fails because of the network or the balance, Guyrapu reads with the *Backup Windows voice* and warns once. *Voice licenses*, in the *Help* menu, opens the license of each downloadable pack in the browser.

### Manage voices

The *Manage voices* window installs, tests and removes voices. It opens from the *Voice* menu or from *Preferences*, *Voices* category. When you choose *Language* and *Voice engine*, the *Voices* list shows those of that engine.

| Key | Action |
|---|---|
| `Tab` | Move through *Language*, *Voice engine*, *Search voice*, *Voices*, *Details*, *Use this voice*, *Install*, *Update*, *Preview voice*, *Remove* and *Close* |
| `Down Arrow` | In *Search voice*, go down to *Voices* without closing the dialog |
| `Enter` | In *Voices*, play the preview |
| `Delete` | In *Voices*, remove the chosen packs |

1. Select one or more voices and press *Install*.
2. Wait for the download: they are installed together, with a single wait you can cancel.
3. For installed packs, use *Update* or *Remove*. *Remove* asks for confirmation.

With Phonon, the pack is the whole language and all its voices are installed together. If the processor does not support Phonon voices, Guyrapu warns before downloading them. The natural Windows voices are Dalia, Jorge, Elvira and Álvaro, and after installing them they are used with the *Windows SAPI 5* engine. If the pack list does not load, press *Retry*.

*Use this voice* sets the chosen voice as the main voice. The same button appears when you finish installing a pack.

Each row in *Voices* says name, gender, language, quality, status and a notice if the license limits use. *Details* shows size, status, quality or age, license and use; in the natural ones, origin and engine.

Piper quality is very low, low, medium or high; Phonon age is young, young adult, adult, middle-aged or older adult.

The use appears in the row and in *Details* with a sentence: «Use: free, commercial use allowed.», «Use: non-commercial only. A live stream with income is commercial use.», «Use: research only. The voice comes from data with a research license.» or «Use: not confirmed. The voice's model card does not state its license or the data it comes from.». The license is in *Details*, with a link, and in *Voice licenses*.

*Preview voice* plays the chosen sample, the same as `Enter` in the list. With Phonon it uses the longest one of each voice.

### Sound families

Each message, event and notice has a sound. In *Preferences*, *Sounds* category, you choose the theme, *Default* or *Soft*, and each sound can be silenced separately. *Sounds* has a context menu with *Play sound*.

| Family | When it plays |
|---|---|
| *Completed* | What you asked for was completed successfully. |
| *Error* | What you asked for could not be done. |
| *In progress* | Something is running or waiting. |
| *On* | Something turns on or comes back. |
| *Off* | Something turns off or stops. |
| *Warning* | Something is worth checking. |
| *Disconnected* | Something live is interrupted or stops responding. |
| *Reconnected* | That same thing comes back. |
| *Broadcast and live stream* | The state of the broadcast and the live stream. |
| *Chat* | The messages and events of the chat. |
| *Downloads* | The progress and result of downloads. |
| *Artificial intelligence* | The queries and answers of the AI. |
| *Music* | What happens with the songs. |
| *Indicators* | The notices of the lists, the framing and the microphone. |
| *Application* | The start of Guyrapu and the updates. |

### Your own theme

1. Copy the `sounds/themes/default` folder with another name.
2. Change or add files: each file with the name of a sound plays for that sound, for example `superchat.wav` for *Super Chat*.
3. If the file of a sound is missing, the one of its family in the theme plays or, if that is missing too, the one of the default theme.

| File | When it plays |
|---|---|
| **Completed** | |
| `copiar.wav` | *Text copied*, *Action completed*, *Voice changed*, *Message sent*, *Comment posted*, *Moderation action*, *Reading queue cleared*, *Clip saved*, *Screenshot added*, *Search with results*, *Search without results*, *Download added to the queue* and *Update ready to install*. |
| **Error** | |
| `error.wav` | *Error*, *AI error*, *Search failed*, *Formats unavailable* and *Black screenshot detected*. |
| **In progress** | |
| `espera.wav` | *Waiting*, *Connecting*, *Player busy*, *Query sent to the AI*, *Search in progress*, *Loading formats*, *TikTok is limiting queries* and *Preparing the broadcast*. |
| **On** | |
| `reanudar.wav` | *Reading resumed*, *Connected*, *Recording started* and *Recording resumed*. |
| **Off** | |
| `pausa.wav` | *Reading paused*, *Chat disconnected*, *Recording stopped*, *Recording paused*, *AI query canceled* and *Download canceled*. |
| **Warning** | |
| `aviso.wav` | *General alert*, *Recording problem*, *Other Restream destinations*, *Global shortcuts already in use* and *Weak Restream signal*. |
| **Disconnected** | |
| `transmision_problema.wav` | *Broadcast problem*, *Reconnecting the live stream*, *Live stream with repeated interruptions*, *Restream destination disconnected*, *No Restream signal*, *Chat disconnected*, *OBS is not responding* and *Playback interrupted*. |
| **Reconnected** | |
| `transmision_recuperada.wav` | *Broadcast restored*, *Restream destination back*, *Restream signal restored*, *Chat reconnected* and *OBS is responding again*. |
| **Broadcast and live stream** | |
| `al_aire.wav` | *Live stream in progress*. |
| `transmision_detenida.wav` | *Broadcast stopped*. |
| `fin_directo.wav` | *Live stream ended*, *Live stream close confirmed* and *Playback finished*. |
| `directo_pausado.wav` | *TikTok live stream paused*. |
| `directo_reanudado.wav` | *TikTok live stream continues*. |
| **Chat** | |
| `mensaje_nuevo.wav` | *New chat message*. |
| `mensaje_tiktok.wav` | *TikTok message*. |
| `mensaje_propietario.wav` | *Channel owner message*. |
| `mensaje_moderador.wav` | *Moderator message*. |
| `mensaje_verificado.wav` | *Message from a verified account*. |
| `mensaje_miembro.wav` | *Message from a channel member*. |
| `superchat.wav` | *Super Chat*. |
| `nuevo_miembro.wav` | *New channel member*. |
| `seguir.wav` | *New live stream follower*. |
| `compartir.wav` | *Someone shared the live stream*. |
| `cofre.wav` | *Gift chest received*. |
| `me_gusta.wav` | *Live stream like*. |
| `regalo_chico.wav` | *Small gift or Super Chat*. |
| `regalo_mediano.wav` | *Medium gift or Super Chat*. |
| `regalo_grande.wav` | *Large gift or Super Chat*. |
| `entrada.wav` | *Someone joined the live stream*. |
| `encuesta.wav` | *Poll opened*. |
| `encuesta_fin.wav` | *Poll ended*. |
| `meta.wav` | *Goal reached*. |
| `batalla.wav` | *Battle started*. |
| `batalla_fin.wav` | *Battle ended*. |
| **Downloads** | |
| `descarga_avance.wav` | *Download progress*, *Download started* and *Processing download*. |
| `descarga_quieta.wav` | *Download stalled*. |
| `descarga_completada.wav` | *Download completed*. |
| `descarga_fallida.wav` | *Download failed* and *Partial download*. |
| `cola_descargas_terminada.wav` | *Download queue finished*. |
| **Artificial intelligence** | |
| `ia_analizando.wav` | *The AI is analyzing*. |
| `ia_respuesta.wav` | *AI response*. |
| **Music** | |
| `musica_tema.wav` | *Song changed*. |
| `musica_fin.wav` | *End of the music queue*. |
| `musica_fallo.wav` | *Error playing the song*. |
| `musica_igualando.wav` | *Volume matching*. |
| `musica_igualada.wav` | *Volume matching complete*. |
| **Indicators** | |
| `orilla.wav` | *Start or end of a list*. |
| `encuadre_fuera.wav` | *Face outside the frame*. |
| `encuadre_dentro.wav` | *Face back in the frame*. |
| `microfono_bien.wav` | *Microphone level good*. |
| `microfono_revisar.wav` | *Microphone level to check*. |
| `microfono_sin_senal.wav` | *No microphone signal*. |
| **Application** | |
| `app_inicio.wav` | *Application start*. |
| `actualizacion_disponible.wav` | *Update available*. |

## Player

Guyrapu plays the live stream video inside the application, with the commands in the *Player* menu. Each jump says the distance to the live stream, for example «40 seconds behind the live stream». On YouTube you can go back up to an hour. If the connection fails, Guyrapu reconnects at the same point. If the video and the audio stay silent because of an error, Guyrapu reopens playback automatically.

With the focus on the video, the digits `0` through `9` move the position slider to 0, 10, 20 percent and so on up to 90 percent of the video, as on YouTube. Guyrapu announces the position it moved to.

The *Show video* button, which is also in the *Player* menu, shows or hides the picture. What it starts with is chosen in *Preferences*, *Player* category:

| Option | What it does | Default |
|---|---|---|
| *Play sound only, without the picture* | Hides the picture, and jumps are almost immediate. | Selected, except in a new installation without a screen reader open |

## <a id="musica"></a>Music

Guyrapu plays music while you stream. The commands are in the *Music* menu; *Choose music…* opens its window.

### The Music window

*Collections* has the *Library*, which is your music folder, and your playlists. When you choose one, *Songs* shows what it contains, and *Search* filters as you type, with or without accents. Each song can be played now or next, and added to the queue or to a playlist. *Show the queue* shows what is going to play, and *Open link…* adds YouTube videos or playlists.

At the end of the window is the song that plays and where it is, with buttons to pause, change song, shuffle and repeat, and the *Music volume* slider.

With several songs chosen, *Play*, *Add to the queue*, *Add to the playlist* and *Delete* act on all of them with a single announcement.

| Key | Action |
|---|---|
| `F6` / `Shift+F6` | Move to the next or previous zone: *Collections*, *Songs*, *Playback queue* and the playback buttons |
| `F2` | Rename a playlist in *Collections* |
| `Ctrl+Alt+M` | Mute or turn on the music; *Mute the music* |
| `Delete` | Delete the song in *Playlist songs* |
| `Alt+Up Arrow` / `Alt+Down Arrow` | Move it in the list |
| Applications key | Menu of *All songs*: *Add all to the playlist* adds the ones in the search |
| `Ctrl+A` / `Ctrl+Space` | Select songs |
| `Enter` | Play in both lists |

### Playlists

Creating or editing playlists opens a dialog. *All songs* shows a check box for each song, selected if it is in the list; when you change it, the song is added or removed.

### Preferences, *Music* category

| Option | What it does | Default |
|---|---|---|
| *Music folder* | Library folder. | Music, next to the application |
| *Music volume* | Adjusts the volume. | 50 |
| *Lower music while the voice speaks* | Lowers it while the voice speaks. | Cleared |
| *Lower music while media plays* | Lowers it while it plays. | Selected |
| *Music volume when lowered* | Volume when lowered. | 30 |
| *Match song volume* | Similar volume. | Selected |
| *Crossfade between songs, in seconds* | Duration. | 6 seconds |
| *Use keyboard media keys* | Control the queued music; the media panel shows what is playing. | Selected |
| *Use music shortcuts in any application* | Shortcuts in OBS or games, without reaching other applications. In a table, such as File Explorer, NVDA uses `Ctrl+Alt` with the arrows; press `NVDA+F2` first. | Cleared |

*Match the volume*, in *Music*, matches the songs without modifying the files. It plays a sound when it finishes and says how many were matched. The initial dialog has *Do not ask again*.

### <a id="pedidos-del-publico"></a>Audience requests

1. Turn on the music command in *Commands*.
2. Adjust it in *Preferences*, *Music* category, *Audience requests* group.

| Option | What it does | Default |
|---|---|---|
| *Play requests* | Chooses where they play. | *Before the rest of the queue* |
| *Maximum request length, in minutes* | 1-60. | 10 minutes |
| *Pending requests per person* | 1-10. | 2 |
| *Pending requests in total* | 1-50. | 10 |
| *Reply in chat when a request is not added* | Replies on YouTube with the name and the reason; on TikTok it does not. The streamer is always warned. | Selected |

*Before the rest of the queue*: after the current song and the earlier ones, in order of arrival, also with random order. *At the end of the queue*: at the end. *Now, stopping the current song*: as soon as it is resolved. When nothing is playing, it starts in all three cases. Repeated songs and blocked titles are not added. A request stays pending until it plays or is left out.

## Going live

Guyrapu starts and ends the live stream with OBS Studio, to YouTube or to several platforms with Restream.

### <a id="instalar-obs"></a>Install OBS

If OBS is not on the computer, Guyrapu downloads it from its official site, installs it and prepares its profiles. It is done from the *Initial setup wizard* or with these steps:

1. Choose *Install OBS…*, in the *OBS* menu.
2. Accept the administrator permission that Windows asks for.
3. If Windows Firewall asks about networks, choose *Cancel*: Guyrapu does not need it.

### Getting ready to broadcast

1. Turn on the OBS WebSocket server in *Preferences*, *OBS* category.
2. For YouTube, start the Google session and enable live streams on the channel.
3. For Restream, connect the account and create a profile: [Restream](#restream).
4. In *Profiles*, assign a different profile for horizontal, vertical or recording: [OBS profiles](#obs-profiles).

If OBS is closed, it opens it in the notification area. If the NVDA screen curtain would leave a capture black, it warns, says how to fix it and offers to switch to Windows 10 capture.

### <a id="transmitir"></a>Starting the live stream

1. Press *Broadcast live*, next to *Connect*; *Broadcast to* opens with the previous destination.
2. Choose *YouTube* or a Restream profile and press *Continue*.
3. Guyrapu checks the scene: empty, black image or muted microphone. With *TikTok* and no stream key in OBS, it says where to write it.
4. If there is a problem, *Cancel* is selected. When broadcasting to TikTok, if Restream sends to active destinations, it confirms before starting, with its own sound and focus on *Cancel*, and suggests another profile. An error when starting appears in a dialog.
5. For YouTube, type the title, the description and the privacy; the rest is optional and is remembered. For tests, use *Unlisted*.
6. When it starts, it connects the chat and announces it.

If the connection is lost, YouTube waits without ending the live stream. Closing Guyrapu does not interrupt it and, when you open it, it recognizes it. If it was closed without a connection with a YouTube live stream open, it warns and ends it when the connection comes back, even if the application stays closed. With YouTube and TikTok, *Copy live stream link* gives both, one below the other.

*End live stream* asks for confirmation, with *Keep broadcasting* selected. When it ends, it says the dropped frames, whether it was due to the connection, the computer or the scene, and what to change. OBS goes back to the previous profile, also when it is canceled before it starts.

### <a id="microfono"></a>Microphone

*Mute OBS microphone*, in the *OBS* menu, mutes or turns on the microphone. When you turn it on, Guyrapu says the device and warns if no sound comes in.

*Choose a device…*, in the *Audio* tab of the *OBS panel*, decides which one is used. If OBS has none, it offers to add the Windows default one, which plays in all scenes. If Windows has the microphone blocked, Guyrapu explains where to allow it.

### Recording and saving clips

With *Record while broadcasting*, in the *Broadcast* menu, OBS records the live stream. If the recording does not start, a warning plays and the live stream continues. To record without broadcasting, use the *OBS* menu or the *Recording* tab of the *OBS panel*.

*Save clip* saves the last 30 or 60 seconds, according to *Clips* in *Preferences*, *OBS* category. With *Allow {comando} in chat*, anyone saves a clip with `!clip` and a wait chosen there. When you stop or save a clip, it says the file name.

### Chat on video

The chat on video shows messages and gifts over the image, with a color per person. It is added with *Add source…*, *Chat on video…*, in *Scene* of the *OBS panel*. Guyrapu recognizes as chat any OBS browser source that shows its panel, even if it has another name. In another application, such as Streamlabs, use this link:

    http://127.0.0.1:8730/chat

*Chat on video design*, in *Preferences*, *OBS* category, decides how the audience sees it. The change reaches OBS at once, and *Appearance for the audience* describes the chosen design:

- *Cards*: each message goes in a dark card that lets some of the video show through, with the person's initial in color.
- *Subtitles*: white letters with a dark outline and no boxes. It is the one that covers the least.
- *Bubbles*: rounded white balloons with large dark letters. It is the most striking.

Custom designs are in the same list. An AI application can create them, and there you can rename or delete them.

Alerts that you did not choose a style for match the chat: *Band* with *Cards*, *Classic* with *Subtitles* and *Card* with *Bubbles*. If you used Guyrapu before version 3.0.0 beta 12, they stay on *Classic*.

## <a id="panel-obs"></a>OBS panel

The *OBS panel* brings together in tabs what is done with OBS and it opens from the *OBS* menu; if it is closed, the panel opens it. Everything can still be done in OBS, and the OBS plugin for NVDA works the same.

The panel starts by saying whether you broadcast, where and for how long, with the scene, the microphone and the recording. The microphone has a meter, and if five seconds pass without sound, a written notice appears. Without a connection to OBS, each list says so, and *Connect*, in the *General* tab, opens it and connects.

### General

The *Status* list summarizes the broadcast, the scene, the microphone, the recording, the profile, the computer usage and the space to record. What needs attention comes first. *Show OBS* brings the OBS window to the front from the notification area.

If OBS takes a while or stops responding, it warns and takes care of the live stream, with disconnection and reconnection sounds. The panel keeps responding and can be closed. With the live stream on air, notices do not open a dialog over the game. When it comes back, cards for commands, alerts and goals that waited more than a minute are discarded; scheduled messages and polls do not expire.

*Close OBS*, in the *OBS* menu, closes without forcing, so it does not ask about safe mode. If it is broadcasting or recording, it warns and does not close it.

If you ask to record or apply a layout while OBS is still fulfilling the previous request, Guyrapu says so and does not start the second one.

### OBS preferences

In *Preferences*, *OBS* category, these options take care of the live stream and the scene.

| Option | What it does | Default |
|---|---|---|
| *Keep layout of the on-air scene* | Puts back what moves. If another application moves sources, it warns and stops keeping the layout. | Cleared |
| *Window capture that follows the active window* | Shows the application in use, or the full screen, without the taskbar and without touching OBS. Window and screen captures stay in the same place on the video, also in a layout. | Cleared |
| *Clips* | Length of the video OBS saves. | 30 seconds |
| *Allow {comando} in chat* | Save a clip with `!clip` in the chat. | Selected |
| *Wait between chat clips* | Minutes between chat clips. | 1 minute |

### Scene

The *Scenes* list marks the one on air with *Current scene* and says how many sources it has. *Change scene* puts it on air and *Add scene…* creates another one; double-click changes the scene. Browsing it does not change what is broadcast.

*Create vertical version*, in the context menu, copies the scene with «vertical» in the name, the same sources and a vertical layout. When broadcasting vertically, the copy is sent and at the end the previous one comes back.

*Sources* shows those of the chosen scene. Each row says whether it is hidden, covered or outside the video, where and what part it occupies, with the words of the size and position dialog. If it does not fit, it suggests *Apply layout…*. *Size and position…* puts it in one of nine positions, from one fifth to the full width; *Move with arrows* moves it in steps. With no sources, it says how to add one.

*Add source…* adds a camera, window, game or screen capture, image, media file, text, chat on video and a source from another scene. It also offers *Web page…*, for an internet page or an HTML file on the computer, such as an animated background.

*Apply layout…* distributes the scene into *Full screen*, *Picture-in-picture* or *Split in two*, and chooses source, corner, split and chat. Each layout supports a background, image, video or any source, which covers the video behind everything else and avoids black bars in vertical. *Split in two* leaves the two parts together and what is left over goes to the edge, where the background is seen; in *Picture-in-picture*, the camera goes in the corner of the game.

If the aspect ratio does not match, choose a fit: *Fit* shows the whole source, *Cover* crops and *Automatic* covers with the camera. *Save as…* saves a custom layout. *Fit to the video* enlarges the source to cover the video, as in OBS. In vertical, *Split in two* stacks the sources and the chat in a strip goes below.

*Save arrangement…* saves the position, size, crop, order and visibility of each source; *Apply layout…* recovers it. Guyrapu remembers the last layout of each scene and applies it on air with `Ctrl+Alt+Shift+D` or *Reapply layout* in *OBS*. *Undo all changes* returns the scene to when the panel was opened.

| Key in the Scenes list | Action |
|---|---|
| `Enter` | Change to that scene |
| `F2` | Rename |
| `Ctrl+D` | Duplicate |
| `Delete` | Delete |

| Key in the Sources list | Action |
|---|---|
| `Space` | Show or hide |
| `Alt+Enter` | Properties |
| `F2` | Rename |
| `Ctrl+D` | Duplicate |
| `Delete` | Delete |
| `Ctrl+Home` / `Ctrl+End` | Bring to front or send to the back |
| `Ctrl+Up Arrow` / `Down Arrow` | Bring forward or send backward |
| `Ctrl+Z` | Undo |

| Key in Move with arrows | Action |
|---|---|
| Arrows | Move 10 pixels |
| `Ctrl` and arrows | Move 50 pixels |
| `Shift` and arrows | Move 1 pixel |
| `Enter` | Confirm |
| `Esc` | Undo the movement |

### OBS profiles

The *OBS profiles* list shows each profile, its orientation and what it is used for: horizontal, vertical or recording. It marks the one OBS has with *In use*.

- *Use this profile* switches OBS to that profile.
- *Use for…* chooses what it is used for; also in *Preferences*, *OBS* category, where *The profile OBS is using* leaves OBS as it is.
- *New…*, *Duplicate…* and *Delete profile* create, copy and delete profiles.
- *Edit settings…* changes the canvas, the output, the frames per second, the encoder, the broadcast, the recording, the clip buffer and the audio, including the monitoring listening device. The encoder prepares image and sound.
- *Prepare profiles…* creates a horizontal profile, a vertical one and one for recording, checks which settings work, assigns them and says what it did. Existing profiles do not change. It shows progress in a window, with a wait sound, and leaves the error written if it fails; it closes with `Esc`.

When broadcasting or recording without a live stream, it switches OBS to the assigned profile and at the end it goes back to the one it had. Editing the settings of an unused profile does not change the OBS profile. When changing profiles, it first matches the destination audio to the one of the profile in use, so OBS does not ask to restart.

With no profiles, it says how to create one. *New…* creates the profile and opens its settings. In the list, `Delete` removes, `Enter` opens the settings and the Applications key opens a menu with the same actions as the buttons.

### Broadcast

*Broadcast live* opens *Broadcast to*, the same as the button in the main window, and *Restream…* opens the Restream window. During the live stream, *End live stream* ends it the same way, including the YouTube live stream.

*Test computer…* records for a few seconds with the profile in use to see whether it drops frames. If it does, it tries lighter settings and offers to save them. With the Aitum Vertical Canvas plugin, it includes the vertical canvas (the OBS video area) for both orientations. The recordings are deleted.

*Test connection…* does a private live stream on YouTube, which nobody sees and which is deleted, to know what bitrate it supports, and offers to save it. It needs the Google session.

The tests show progress in a window with a wait sound and leave the error written if they fail; they close with `Esc`. If an attempt fails because of OBS, it retries it and continues. If the session expired, it says so and explains how to start it again.

### Audio

The *Audio sources* list shows each source with its status, with *Muted* if it is muted, and its filters, and says so if there are none. The buttons act on the chosen source:

- *Mute* mutes or turns it on.
- *Test level* says every five seconds whether the level is right, low or high, or whether it is clipping, until you press *Stop test*.
- *Filters…* turns on noise suppression, the noise gate and gain. If OBS already had one, that one is used.
- *Listen* lets you hear the source with its filters through the OBS monitoring device. Use headphones to avoid feedback.
- *Choose a device…* sets the microphone.

### Recording

*Begin recording* and *Stop recording* record without broadcasting. *Pause recording* pauses the recording or warns like the menu command. The *Recordings and clips* list brings together the recordings and the clips, from newest to oldest. Double-click opens the recording. The context menu opens the file or its folder, copies the path or removes it from the list without deleting it. If OBS converts the recording to MP4, the list shows the MP4.

## <a id="restream"></a>Restream

Restream sends a single broadcast to several platforms at once. Its window opens with *Restream…*, in the *Broadcast* menu, and has four tabs.

### Account

Here you connect the Restream account, which is created on its website, and see which destinations it sends to.

### Destinations

Destinations are the channels the broadcast reaches, each with its platform. *Add destination…* opens Restream in the browser to add a channel, or adds a manual one with server and key. The context menu lets you turn it on or off, change its title and open or copy its link.

### Profiles

A profile saves which destinations are broadcast to and in which orientation. Profiles appear in *Broadcast to* when starting a live stream. Each one has:

- *Orientation*: *Horizontal*, *Vertical* or *Horizontal and vertical at the same time*.
- *YouTube, the channel of your Google session*: adds that channel, and Guyrapu creates the live stream there with the data you type.
- *Chat that Guyrapu reads*: YouTube, TikTok or both.

### Horizontal and vertical at the same time

With *Horizontal and vertical at the same time*, the horizontal goes to YouTube and the vertical to the other destinations, such as TikTok. The profile must include YouTube, whose channels are turned off during the live stream.

The Aitum Vertical Canvas plugin is required, which is downloaded from github.com/Aitum/obs-vertical-canvas/releases and installed with OBS closed. The first time, Guyrapu prepares it, and if OBS is open, it closes it and opens it again.

Each scene needs its vertical version, which is made with *Create vertical version* in the [OBS panel](#panel-obs). When you change scenes during the live stream, the vertical video changes too. If it is interrupted, the horizontal continues, a warning sounds and Guyrapu retries it every 30 seconds. *End live stream* stops both.

### Events

Here are the Restream live streams: upcoming, in progress and previous, according to what is chosen in *Show*. *Event detail* says the status, the times, the destinations and the description. The context menu opens the live stream, copies its links and adds the statistics.

### Warnings during the live stream

With a Restream profile, Guyrapu warns with a sound if Restream stops receiving the OBS signal, if the signal is weak or if a destination disconnects, and also when it comes back.

## Camera framing

If the current scene has a camera, Guyrapu says how many faces there are and whether the person is centered, far away, sideways or outside the edge. It also says whether light is missing or there is backlight, and whether the image froze. Left and right are said as the movement you have to make: «Move to your left.». The image is analyzed on the computer and is not sent anywhere. If Windows has the camera blocked, Guyrapu explains where to allow it.

The commands are in the *OBS* menu:

- *Announce camera framing* says the framing. Twice in a row, it starts the guide with beeps, which sound from the side you have to move to, higher for up and lower for down. In the center a confirmation sounds.
- *Notify when the face leaves the frame* warns with a sound when the face stops being seen and with another when it is seen again.
- *Show or hide the camera* hides the camera from the scene without turning off the device.

*Camera background…* removes or blurs what is behind the person, or changes it for an image or a video, and says how it ended up. It is in the context menu of the camera, in the *Scene* tab of the *OBS panel*.

In *Preferences*, *Camera* category, you choose the OBS camera, the guide sound and whether left and right are inverted.

## Interaction

The *Interaction* window prepares what the audience sees and hears in the live stream. It opens with *Open Interaction…*, in the *Interaction* menu, or with `Ctrl+Shift+A`, and returns to the last page you used. `F1` opens the help for the page.

*Commands* responds to what the audience types, *Alerts* to what happens in the live stream, and *Scheduled messages* is what appears on its own every so often. Then come *Polls*, *Questions*, *Goals*, *Media*, *Styles* and *Blocked words*. On each page, the buttons are the main actions, and the rest is in *More actions*.

### <a id="contenido"></a>Content

Fields common to *Commands*, *Alerts* and *Scheduled messages*:

| Field | What it does | Default |
|---|---|---|
| *Text* | What appears on the video or in the chat. |  |
| *Show in* | The place where it appears: *Video*, *Chat* or *Chat and video*. |  |
| *Media item* | An image, a video or a sound from the *Media* page, or *None*. |  |
| *Seconds on screen* | How long it lasts on the video. |  |
| *Style* | The appearance it has on the video. |  |

A text or a media item is required. What goes to the chat allows up to 200 characters. These variables can be used in the text:

| Variable | Is replaced by |
|---|---|
| `{usuario}` | The person's name. |
| `{contador}` | The number of times the command responded. |
| `{texto}` | What the person wrote after the command. |
| `{cantidad}` | The amount of the Super Chat or gift. |
| `{regalo}` | The name of the gift. |

### <a id="comandos"></a>Commands

Commands respond to what the audience types with a card on the video and a text in the chat that the voice reads. To create one:

1. In *Commands*, press *Add*.
2. Type the *Word* and the *Text*.
3. Choose *Show in* and press *OK*.

`F2` says how many commands responded and which was the last one. In addition to the fields of [Content](#contenido), a command has these:

| Field | What it does | Default |
|---|---|---|
| *Word* | What the audience types to trigger it. |  |
| *Location* | The place of the word: *At the beginning of the message* or *Anywhere in the message*. |  |
| *Alias* | Other words that also trigger it, separated by commas. |  |
| *Permission* | The people who trigger it: *All*, *Moderators only*, *A list of names* or *Shortcut only*. |  |
| *Wait between uses (seconds):* | The minimum time between one reply and another. |  |
| *Wait per person (seconds):* | The time the same person waits to use it again. |  |
| *Shortcut* | You activate it from any application, with `Ctrl+Alt+Shift` and a number from 1 to 9. | *None* |

*Pause commands*, in the *Interaction* menu or with `Ctrl+Alt+Shift+C`, stops all of them. Guyrapu brings two commands of its own, which are edited like the others:

| Command | What it does | Default |
|---|---|---|
| List | Says which commands there are. | `!commands`; `!comandos` in Spanish and Portuguese |
| Music | Lets you request songs. | `!music`, `!musica` and `!cancion` in Spanish and Portuguese; off |

The music one accepts a link or a name, adds the song to the queue and replies with the title. Its limits are in [Audience requests](#pedidos-del-publico).

### <a id="alertas"></a>Alerts

An alert appears when a Super Chat, a membership, a follower or a TikTok gift arrives. It can show a card with an image on the video and write in the chat. To create one:

1. In *Alerts*, press *Add*.
2. Type the *Name*, choose the *Event* and type the *Minimum amount*.
3. Type the *Text*, choose an image in *Media item* and *Chat and video* in *Show in*.
4. Press *OK*.

In addition to the fields of [Content](#contenido), an alert has these:

| Field | What it does | Default |
|---|---|---|
| *Name* | The one that appears in the list. |  |
| *Event* | What triggers it, for example *Super Chats and gifts*. |  |
| *Minimum amount* | From which amount it appears. |  |
| *Permission and cooldown* | The people who trigger it and the time between one and another. |  |

| Option | What it does | Default |
|---|---|---|
| *Notify when shown on video* | The voice says «Alert Thanks for the Super Chat on video, from Ana.». | Cleared |

### <a id="mensajes-automaticos"></a>Scheduled messages

A scheduled message appears on its own every so often, on the video, in the chat or in both. To write in the chat, the [Google session](#sesion-google) and a connected YouTube live stream are needed. To create one:

1. In *Scheduled messages*, press *Add*.
2. Type the *Name* and the *Text*.
3. Choose an image in *Media item* and *Chat and video* in *Show in*.
4. Type the *Minimum interval, in minutes* and press *OK*.

The other fields are those of [Content](#contenido). They appear one at a time, and *Chat messages in between* prevents them from appearing one after another when nobody writes.

YouTube blocks links in the chat, so it is best to type the user name. If YouTube rejects a message, scheduled messages stop and Guyrapu warns once.

### <a id="encuestas"></a>Polls

In a poll, the audience votes from the chat with `!1`, `!2` and the numbers that follow. It has a question, its answers and a duration, and it is started from the *Polls* page with a connected live stream or in a rehearsal. The video shows each option with its votes and a bar, how to vote and the time left.

`Ctrl+Alt+Shift+I` reads how it is going and `Ctrl+Alt+Shift+E` closes it early. The voice warns when 10 seconds remain and when the leader changes.

| Option | What it does | Default |
|---|---|---|
| *Notify when 10 seconds remain and when the leader changes* | Gives those two notices. | Selected |

### <a id="preguntas"></a>Questions

The audience leaves questions with `!pregunta` or `!q`, one per person, and the *Questions* page shows them in order of arrival. *Show on the video* puts the chosen one in the audience's view. Afterwards you can mark it as answered or delete it. `Ctrl+Alt+Shift+R` reads the first one in the queue.

### <a id="metas"></a>Goals

A goal counts likes, followers, members, gifts or Super Chats up to the target you set. The audience can see the progress on the video, such as «Followers: 12 of 50», with a bar, and a card when it is reached. The voice warns at halfway, near the target and when it is reached.

The TikTok like ones also count the ones that arrived before connecting the chat.

| Option | What it does | Default |
|---|---|---|
| *Notify at halfway and near the target* | Gives those two notices. | Selected |

### <a id="medios"></a>Media

Media are the images, videos and sounds used by commands, alerts, scheduled messages and goals. They are added with *Add*, or by copying them into the folder that *Open folder* opens:

- Images: `.png`, `.jpg`, `.jpeg`, `.bmp` and `.gif`.
- Videos: `.mp4`, `.webm`, `.mov` and `.mkv`.
- Sounds: `.wav`, `.mp3`, `.ogg` and `.m4a`.

*Listen* plays the media item and says its description. `Esc` stops it. *Describe image* asks the artificial intelligence for a sentence about the image, to know what the audience sees. *Create command* prepares a command with that media item.

Guyrapu matches the volume of sounds and videos when they are added. Each one also has its *Volume*, from 0 to 200, and *Volume of the media in the video* balances them all with the voice and the game.

*Delete* also deletes the file, and before that says how many *Interaction* items use it.

### <a id="estilos"></a>Styles

A style defines the font, the colors, the background, the area and the animation of what appears on the video. *Set as default…* leaves it for all the items of a type, for example alerts.

*Test* builds the card off air and says where it appears, how much space it takes and whether it has font or contrast problems. That way you can know how it looks without seeing it.

### <a id="palabras-bloqueadas"></a>Blocked words

The words on this page are hidden in what the video shows of the audience, in the name and in the text. For example, `spam` becomes `***`. Text made almost entirely of symbols is not shown.

### <a id="probar-sin-directo"></a>Test without a live stream

*Test without a live stream…*, in the *Interaction* menu, rehearses what you prepared without going on air or writing in any chat. It does not open with a live stream connected.

1. Choose the *Platform* and the *Type*, for example a message, a Super Chat or a gift.
2. Type the author and what the type asks for.
3. Press *Send*.

*Results* says what responded, such as «The command !hola responded.» or «The goal advanced to 12 of 50.». If nothing responded, it says why: there is no command for that message, it is in cooldown or paused, or the permission does not reach that person.

What goes to the video is seen in OBS. *Describe how it looks* asks the artificial intelligence to tell how what you last sent ended up. When you close the window, the rehearsal ends and nothing you sent remains.

### Global shortcuts

The interaction shortcuts start with `Ctrl+Alt+Shift` and work from any application, also from a game. They let you pause, skip or clear what appears on the video, mute the media, pause commands and close the poll. Panic mode empties the video at once and lets nothing else in until you turn it off. They are in the table [Keyboard shortcuts](#keyboard-shortcuts), in the family *Live interaction*.

## <a id="descargas"></a>Downloads and history

The *Download manager* saves videos, audio or YouTube playlists in MP4, WebM, MP3 or M4A. What is downloaded stays in the Downloads folder, next to the application. The *Live stream history* remembers the live streams you opened.

### Downloading

1. Open *Download manager* with `Ctrl+Shift+D`.
2. In *Search on YouTube*, type in *Search or paste link* and press *Search*.
3. Press `Space` on a result to play it in the music without downloading it.
4. Choose *Format* and *Quality*, which are next to *Download*, and press *Download*.

To see more results, press *Show more*. Downloads go two at a time, and the rest wait in the queue.

If a download does not advance in two minutes, Guyrapu stops it and warns. *Retry* resumes it where it left off. If they all fail, use *Update yt-dlp…*, in the *Tools* menu.

### Viewing the history

The *Live stream history* has one tab for YouTube and another for TikTok. `Enter` opens the chosen live stream again.

## Spoken status

`F2` says in a few sentences how everything is going: the connection, the live stream, the viewers, the messages read and the donations. It is also in the *Voice* menu, as *Announce status*. Twice in a row, it opens *Session status*, with one piece of data per line.

While you broadcast, it also says what part of the frames of the last minute was seen with delay, which is what the audience sees stuttering.

The data is chosen in *Preferences*, *Status (F2)* category, in the *What F2 says* list. `Space` selects or clears each one.

`Ctrl+Alt+Shift+I` does the same with the interaction: the poll, the battle, the goal, what is seen on the video and how many questions are waiting.

## <a id="ia"></a>Asking the AI

An artificial intelligence looks at an OBS capture and describes what it sees, for example if the camera is covered or if a source is seen in black. OBS open, or a video in the player, and a provider key are needed.

### Preparing the query

1. In *Preferences*, *Artificial intelligence* category, choose the provider (Google Gemini, OpenAI, Anthropic, OpenRouter, OpenCode Go, Command Code or another one compatible with OpenAI), the key and the model. *Get key* opens the provider's page to obtain it.
2. When the models are updated, it tests the chosen one with your key and warns if it does not respond or is paid.

The key stays in the Windows Credential Manager. If the format is not the expected one, it warns and offers to use it anyway.

### Asking

1. Open *Ask AI about the picture…*, in the *Artificial intelligence* menu.
2. With *Add screenshot*, choose a scene, a source or the player image.
3. Type the question in *Message* and send it.

| Key | Action |
|---|---|
| `Ctrl+F2` | Describe the scene with short sentences |
| `Ctrl+Shift+F2` | Quick query: sends the scene and reads the response |
| `Ctrl+C` | Copy the chosen message |
| `Ctrl+S` | Save the conversation |

The quick query is used to know how the scene looks without opening any window. With OBS closed, it describes the player image.

The capture and what you type are sent to the provider, and Guyrapu asks for confirmation the first time. A black capture is not sent. If the cause is the NVDA screen curtain, change the capture method in OBS to Windows 10.

## <a id="aplicaciones-ia"></a>AI apps

An AI application installed on the computer, such as Claude Code, can handle Guyrapu for you. You ask it in words to create a scene, change a setting or create a command, and Guyrapu says each change.

1. Open *Preferences*, *AI applications* category.
2. Turn on *Allow an AI application on this computer to use Guyrapu*.
3. Choose the application in *AI application:*: Claude Code, Codex, opencode, Claude Desktop, Cursor or Other application.
4. If it is installed, *Add Guyrapu* connects it; *Remove Guyrapu* disconnects it. *Copy configuration* copies the text to paste it by hand.
5. Press *Open the request log* to see what it requested.

| Option | What it does | Default |
|---|---|---|
| *Allow an AI application on this computer to use Guyrapu* | Opens the channel for the application to use Guyrapu. | Cleared |
| *View only: the AI application cannot change anything* | The application can only read. | Cleared |
| *Add sources and change what they capture while transmitting* | Allows those changes in the on-air scene. | Selected |
| *Notify changes made by the AI application* | Choose *With sound and text*, *Sound only* or *Do not notify*. | With sound and text |

| Area | What it can do |
|---|---|
| Status and session | Read the status of Guyrapu, what happens in the session and the installed manual. |
| Scenes | List, describe, create, rename, duplicate and delete them, and change scenes, also on air. |
| Sources | Add window, game and screen captures, images, media, web pages and text; delete and rename them, change what they capture and transform them. |
| Layouts and arrangements | Apply factory or saved layouts and undo them; save the arrangement of a scene with a name and apply it later. |
| Audio | View audio sources, mute them, change the volume, apply microphone filters, choose microphone and monitoring, and say whether there is a signal. |
| Camera | Add a camera, say whether it is seen black, view and change the virtual background and say how it ended up. |
| View the scene | Look at scenes as an image; if it cannot see images, ask the AI from *Preferences* for a text description, using its quota; read the OBS profile without the stream key. |
| OBS profiles | Read and change resolution, frames, encoder, bitrate, audio and recording as in the profiles window, without changing the key or anything on air. |
| Guyrapu settings | Read and change settings as in *Preferences*: voices, live stream notices, reading format, queue, music requests, YouTube live stream creation, download numbering, AI and its provider and model, camera and OBS clips. |
| Music | Read what is playing, the queue, the volume and the repeat mode; play, pause, change song, stop and adjust the volume. |
| Interaction | Read, create, change and delete commands, alerts, scheduled messages, polls and goals. |
| Polls | Read the open poll and its votes; start a saved one or close it. Starting needs a live stream or a rehearsal; if there is none, it says so. |
| Sounds and F2 | Silence or turn on sounds and choose which parts of F2 are spoken. |
| Chat on video designs | See how each design looks on an OBS scene before choosing it; create, change, rename and delete custom designs, test them in OBS before saving them and describe how they look. |
| Problem reports | Build a report without personal data or audience text and publish it on GitHub only with approval. |

The application never knows the stream key. A source it adds to the on-air scene enters hidden until it checks what it shows. You can also ask it «What can you do with Guyrapu?».

## <a id="sesion-google"></a>Google session

The Google session lets you moderate, write in the chat, comment on videos and create the YouTube live stream. Without it, everything else works.

1. Open *Preferences*, *YouTube* category.
2. Press *Sign in* and authorize in the browser.

The YouTube and Restream sessions are saved encrypted with your Windows account: if you copy the application folder to another computer, start them again.

YouTube limits how much can be requested per day, and that limit is shared among everyone who uses Guyrapu. To have your own, see the [API setup guide](../CONFIGURACION_API.md).

## <a id="sesion-tiktok"></a>TikTok session

The TikTok session lets you write in the chat of TikTok live streams. Without it, everything else works.

1. Open *Preferences*, *TikTok* category.
2. Press *Sign in*: a Microsoft Edge window opens that only Guyrapu uses.
3. Sign in to TikTok and close the Edge window.

The page shows the account that is signed in. To close it, press *Sign out* and confirm.

## <a id="preferencias"></a>Preferences

*Preferences…*, in the *Tools* menu, brings together the configuration by categories. Changes are applied when you press *Save*, and stay in the `data` folder, next to the application.

The categories are in a list, grouped by topic: first those of the application, and then those of reading, live stream, accounts, broadcast and media.

To reach an option without remembering its category, press *Search for an option…* or `Ctrl+F` and type part of its name.

| Option | What it does | Default |
|---|---|---|
| *Language* | Interface language, applied on restart. | According to Windows |
| *Update channel* | Offers only stable versions or also beta. | Stable |
| *Also show important notices in a message box* | Shows important notices also in a dialog, which waits until you close it. | Cleared |

In *General* you also export, import and reset the preferences.

### Changing a shortcut

In the *Shortcuts* category, each action has a button with its shortcut. Press the button and then the new combination. If it is already in use or does not belong to that family, Guyrapu says why and keeps waiting. Fixed shortcuts can be reached with `Tab`: their combination is heard and that they cannot be changed. *Reset shortcuts to factory defaults* returns to the original shortcuts.

| Key | Action |
|---|---|
| `Enter` | Leave the action without a shortcut |
| `Esc` | Cancel |

## Keyboard shortcuts

Each family of shortcuts uses its own modifier keys to act without opening menus.

### Fixed

| Shortcut | Action |
|---|---|
| `F1` | Open the manual at the section for the window |
| `F6` / `Shift+F6` | Next or previous region |
| `Ctrl+Tab` | Change tab |
| `Alt+F4` | Exit |

### Player (Ctrl)

| Shortcut | Action |
|---|---|
| `Ctrl+P` | Play or pause |
| `Ctrl+Left Arrow` / `Right Arrow` | Go back or forward 1 minute |
| `Ctrl+Up Arrow` / `Down Arrow` | Raise or lower the player volume |
| `Ctrl+End` | Go to the live stream |
| `Ctrl+D` | Stop playback |
| `Ctrl+M` | Mute or unmute the audio |
| `Ctrl+F` | Full screen |

### Chat (Alt)

| Shortcut | Action |
|---|---|
| `Alt+Enter` | Go to the writing box |
| `Alt+B` | Search chat |
| `Alt+P` | Chat participation |

### Windows (Ctrl+Shift)

| Shortcut | Action |
|---|---|
| `Ctrl+Shift+B` | Search in Guyrapu |
| `Ctrl+Shift+N` | Recent notifications |
| `Ctrl+Shift+P` | Preferences |
| `Ctrl+Shift+A` | Open the Interaction window |
| `Ctrl+Shift+H` | Live stream history |
| `Ctrl+Shift+R` | Restream |
| `Ctrl+Shift+D` | Download manager |
| `Ctrl+Shift+M` | Music |
| `Ctrl+Shift+I` | Ask the AI about the picture |
| `Ctrl+Shift+O` | OBS panel |

### Live stream and OBS (Alt+Shift)

| Shortcut | Action |
|---|---|
| `Alt+Shift+C` | Connect |
| `Alt+Shift+D` | Disconnect |
| `Alt+Shift+L` | Go to the list of the current panel |
| `Alt+Shift+E` | Copy the live stream link |
| `Alt+Shift+I` | Mark an incident |
| `Alt+Shift+M` | Mute the OBS microphone |
| `Alt+Shift+G` | Start or stop recording |
| `Alt+Shift+P` | Pause or resume recording |
| `Alt+Shift+R` | Save a clip |
| `Alt+Shift+A` | Warn if OBS is overloaded |
| `Alt+Shift+O` | Show OBS |

### Voice and reading (F keys)

| Shortcut | Action |
|---|---|
| `F2` | Announce the status. Twice, open the list |
| `F3` | Announce the author of the last message |
| `F4` | Mute reading |
| `F5` | Pause or resume reading |
| `F7` | Mute sounds |
| `F8` | Stop the current voice |
| `F9` / `F10` | Lower or raise the voice speed |
| `F11` / `F12` | Lower or raise the voice volume |
| `Ctrl+F9` / `Ctrl+F10` | Lower or raise the voice pitch |
| `Ctrl+F2` | Describe the OBS scene |
| `Ctrl+Shift+F2` | Quick AI query |
| `Ctrl+F3` | Announce camera framing. Twice, guide with beeps |
| `Ctrl+Shift+F3` | Notify when the face leaves the frame |
| `Alt+F3` | Show or hide the camera |

### Live stream interaction (Ctrl+Alt+Shift)

| Shortcut | Action |
|---|---|
| `Ctrl+Alt+Shift+P` | Pause or resume the video queue |
| `Ctrl+Alt+Shift+S` | Skip the video message |
| `Ctrl+Alt+Shift+V` | Clear the video queue |
| `Ctrl+Alt+Shift+M` | Mute or turn on the media |
| `Ctrl+Alt+Shift+Q` | Turn panic mode on or off |
| `Ctrl+Alt+Shift+A` | Turn scheduled messages on or off |
| `Ctrl+Alt+Shift+C` | Pause or resume all chat commands |
| `Ctrl+Alt+Shift+E` | Close the poll |
| `Ctrl+Alt+Shift+R` | Read the next question |
| `Ctrl+Alt+Shift+I` | Interaction status |
| `Ctrl+Alt+Shift+D` | Reapply the last layout of the scene on air |

The rehearsal *Test without a live stream…* and the global shortcuts are explained in [Interaction](#interaction).

### Music (Ctrl+Alt)

| Shortcut | Action |
|---|---|
| `Ctrl+Alt+Space` | Play or pause |
| `Ctrl+Alt+Right Arrow` / `Left Arrow` | Next or previous song |
| `Ctrl+Alt+Up Arrow` / `Down Arrow` | Raise or lower the volume |
| `Ctrl+Alt+Shift+Right Arrow` / `Left Arrow` | Go forward or back 10 seconds |
| `Ctrl+Alt+T` | Announce the current song |
| `Ctrl+Alt+M` | Mute or turn on |
| `Ctrl+Alt+D` | Stop |
| `Ctrl+Alt+A` | Shuffle |
| `Ctrl+Alt+R` | Change the repeat mode |

### Chat filter and recent messages (Ctrl+Shift)

| Shortcut | Action |
|---|---|
| `Ctrl+Shift+'` | Previous chat filter |
| `Ctrl+Shift+¿` | Next chat filter |
| `Ctrl+Shift+1` | Read the last message |
| `Ctrl+Shift+2` | Read message 2 from the end |
| `Ctrl+Shift+3` | Read message 3 from the end |
| `Ctrl+Shift+4` | Read message 4 from the end |
| `Ctrl+Shift+5` | Read message 5 from the end |
| `Ctrl+Shift+6` | Read message 6 from the end |
| `Ctrl+Shift+7` | Read message 7 from the end |
| `Ctrl+Shift+8` | Read message 8 from the end |
| `Ctrl+Shift+9` | Read message 9 from the end |
| `Ctrl+Shift+0` | Read message 10 from the end |

The two filter shortcuts use the keys to the right of zero and move through the chat list in menu order, wrapping at both ends. On a Spanish keyboard they are `Ctrl+Shift+'` and `Ctrl+Shift+¡`; on a United States keyboard, `Ctrl+Shift+-` and `Ctrl+Shift+=`.

| Option | What it does | Default |
|---|---|---|
| *Use chat shortcuts in any application* | The shortcuts work with another application in the foreground. | Cleared |

If another application already uses one of these combinations, a tone sounds and Guyrapu says which one.

## Updating

The update dialog looks for a new version, shows what is new and installs it. It only installs versions signed by their author and never one that is not newer than the installed one. It opens with *Check for updates…*, in the *Help* menu.

1. Read what is new and confirm the installation.
2. Press *Open the page* to see it on the web.

Guyrapu closes and opens again in about a minute, and keeps the `data` folder, the downloads and your own sounds. If the new version does not open, it recovers the previous one on its own. *Update channel*, in *Preferences*, *General* category, chooses between stable and beta versions.

## Common problems

### No voices

Add a voice in *Settings, Time & language, Speech*, or choose the OneCore engine in *Preferences*, *Voices* category. Windows 11 neural voices do not appear in SAPI 5. If the chosen engine does not work on the computer, that page warns about it and suggests a natural Windows or Piper voice.

### “Windows protected your PC”

The notice appears because the executable is not signed. Choose *More information* and then *Run anyway*.

### The antivirus warns

It is a common false positive in applications distributed without an installer. Add the Guyrapu folder to the antivirus exclusions.

### The chat is not visible on video

*Announce status* says whether the chat on video is active and whether OBS shows it. If OBS does not show it, check the source on the *Scene* tab of the *OBS panel*.

### Reporting an error

*Report a problem…*, in the *Help* menu, builds a report to notify an error. It does not include personal data or what the audience types. It opens it on GitHub with the form already filled in, or copies it or saves it to a file.

*Open logs folder*, in the *Help* menu, opens the `data` folder. Reproduce the problem and send the files `guyrapu.log`, `guyrapu-debug.log` and, if Guyrapu closed on its own, `guyrapu-fallos.log`.

## License

Guyrapu is distributed with the GPL-3.0 license. See the [LICENSE](../../LICENSE) file.
