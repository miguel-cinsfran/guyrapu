<!-- original: es/MANUAL.md 6ed14f8bc7dd443eeac481f0b46646bf8542251a -->
# Guyrapu, user manual

This is a translation of the Spanish original, made with artificial intelligence. If you find an error, report it at https://github.com/miguel-cinsfran/guyrapu/issues. See the [original in Spanish](../es/MANUAL.md).

Guyrapu reads the chat of YouTube and TikTok live streams aloud, and controls OBS Studio and Restream from the keyboard. It is designed for people who are blind or have low vision and stream, and it is tested with NVDA.

Version 3.0.0 beta 11 · Windows 10 and 11 · [News](CHANGELOG.md)

## Installation

Guyrapu opens from a folder, without installing anything or asking for administrator permissions. It reads the chat of live streams and controls OBS Studio and Restream from the keyboard.

1. Extract the ZIP to the folder you want.
2. Open `Guyrapu.exe`.

You need Windows 10 or 11, an internet connection and at least one Windows voice, which is added in *Settings, Time & language, Speech*. ElevenLabs is optional and requires your own account.

## The main window

The main window brings together the connection, the content and the player of the live stream.

1. Type the link of a live stream or a video in *Link or ID*.
2. Press *Connect*.

When you open Guyrapu, the focus is in *Link or ID*. The *Recent items* list shows the live streams you have already opened.

| Key | Action |
|---|---|
| `Enter` | Open the live stream. |
| `Delete` | Remove it from the history. |

The window has three regions: *Connection*, *Content* and *Player*. In *Content* are the *Live chat*, *Comments* and *Information* tabs. Every change of region or tab is announced.

With a chat connected, the *Link or ID* field can be read and stays in the Tab order; to change it you have to disconnect.

### Search in Guyrapu

*Search in Guyrapu…* in the *Tools* menu, the *Search* button in the column or
`Ctrl+Shift+B` opens the panel to search commands and options. Type a few letters
and choose with the arrows; `Page Up` and `Page Down` jump by seven. `Enter`
runs the selected item or opens the option in *Preferences*. `Esc` closes. With
the field empty it shows recently used items or the ones to get started;
`Delete` removes the selected one from recently used. An unavailable command
says so and does not close the panel.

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

The context menu opens with `Shift+F10` or the Applications key. The menu shows the key of each action, and an action that cannot be used stays in the menu and says why. An empty list says what appears in it and how to add the first item.

### Dialogs

`Esc` closes the dialog or the open window. When a window opens, the focus is on the first useful control, and `F1` opens the manual at the section for the open window.

### Loading and waiting

Controls that are loading or waiting stay in the Tab order and say their status, and while they last a wait sound plays. When they finish, a done or error sound plays. OBS actions without a connection stay in the Tab order, say «no connection with OBS» and warn when you press them.

### Sounds

Sounds play by families: wait, done, error, on and off, disconnection and reconnection, and warning. Each one can be silenced separately in *Preferences*, *Sounds* category, and the detail is in «Voices and sounds».

## <a id="chat"></a>The chat

The chat reads the messages with the chosen voice and lets you moderate, translate and write. Each message sounds according to the author (channel owner, moderator, verified account or member) and the type (Super Chat, membership or TikTok gift).

YouTube Super Chats and stickers sound according to their amount, like TikTok gifts: small, medium and large. If it is interrupted on its own, it sounds like a disconnection, and when it comes back, like a reconnection; connecting or disconnecting it by hand is different.

| Option | What it does | Default |
|---|---|---|
| *Translate chat* | In *Chat* or in *Preferences*, *Reading*, translates and shows the original at the end. | Cleared |

The context menu copies, mutes the author for the session and assigns an alias. With the Google session started, it puts the author in timeout or hides them from the channel.

*Search chat…* (in the *Chat* menu) finds a text and jumps to the message.
*Chat participation…* counts messages per person, adds up gifts and Super Chats, sorts by gifts and saves a text summary.

| Key | Action |
|---|---|
| `Alt+B` | Search text. |
| `Alt+P` | View participation. |

On TikTok, Guyrapu only reads: there is no official way to comment or moderate. Decorative names are read as plain text; each follower is announced once per live stream and is not repeated when the chat reconnects.

With a Restream profile for YouTube and TikTok, both chats share the list and each row says its platform. When it starts, it waits up to 3 minutes for the TikTok chat and warns once if it still does not let the chat be read.

### Live events

TikTok events (joins, likes, followers, gifts, polls, goals, battles) are in *Preferences*, *Live events*. The *Events* list reads each event and its notice with the arrows; the *Alert* dialog changes it.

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

The *Message* box comes after the list; it requires the Google session and a YouTube live stream with the chat open. If something is missing, *Send* says so in its name. Up to 200 characters.

| Key | Action |
|---|---|
| `Enter` | Send the message. |
| `Shift+Enter` | Insert a line break. |

On a published video, *Comments* reads the comments and, with the Google session, lets you comment and reply. *Load more* and *Reload comments* can always be reached with `Tab` and say why they cannot be used. Without a session, *Reply…* always appears and says why it cannot be used.

## <a id="voces"></a>Voices and sounds

Guyrapu reads with SAPI 5 and OneCore, from Windows, and with ElevenLabs, which requires an account. The engine and the voice are chosen in *Preferences*, *Voices* category, where speed, volume and pitch are adjusted. *Test voice* plays a sample with any engine. Local voices say their language; the secondary voice can use another engine.

Phonon and Piper voices are installed from *Manage voices*, in the *Voice* menu or with the *Manage voices…* button in *Preferences*, *Voices* category, and appear there. With Phonon or Piper you also choose the audio output of the chat voice, for example headphones, so it does not go into the live stream.

If a local voice fails, or ElevenLabs fails because of the network or lack of balance, Guyrapu reads with the *Backup Windows voice* and warns once. *Voice licenses*, in the *Help* menu, opens the license of each downloadable pack in the browser.

### Manage voices

*Manage voices…*, in the *Voice* menu or in the button of the same name in *Preferences*, *Voices* category, opens that window.

| Key | Action |
|---|---|
| `Tab` | Move through *Language*, *Voice engine*, *Search voice*, *Voices*, *Details*, *Install*, *Update*, *Remove*, *Preview voice* and *Close* |
| `Down Arrow` | In *Search voice*, go down to *Voices* without closing the dialog |
| `Enter` | In *Voices*, play the preview |
| `Delete` | In *Voices*, remove the chosen packs |

1. Select one or more voices and press *Install*.
2. Wait for the download: they are installed together, with a single wait you can cancel.
3. For installed packs, use *Update* or *Remove*. *Remove* asks for confirmation.

With Phonon, the pack is the whole language and all its voices are installed together.

Each row in *Voices* says the name, the gender, the language, the quality or age that the engine publishes, its status and a notice if the license limits use. *Details* shows the pack, the engine, the quality of each Piper voice, the age of each Phonon voice, the language, the number of voices, the size, the status, the license and the use.

Piper quality is very low, low, medium or high; Phonon age is young, young adult, adult, middle-aged or older adult.

The use appears in the row as a notice and in *Details* with a sentence: «Use: free, commercial use allowed.», «Use: non-commercial only. A live stream with income is commercial use.», «Use: research only. The voice comes from data with a research license.» or «Use: not confirmed. The voice's model card does not state its license or the data it comes from.». The license is in *Details*, with a link, and in *Voice licenses*.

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

It is chosen in *Preferences*, *Player* category:

| Option | What it does | Default |
|---|---|---|
| *Play sound only, without the picture* | Without the picture, jumps are almost immediate. | Selected |

## <a id="musica"></a>Music

Guyrapu plays music while you stream. The commands are in the *Music* menu; *Choose music…* opens its window.

### The Music window

*Collections*: *Library* (your folder) and playlists. *Search* filters as you type, without accents. *Songs*: *Play now*, *Play next*, *Play all from here*, *Add to the queue* or *Add to a playlist*. *Show the queue*: what is going to play. *Open link…*: adds YouTube videos or playlists to the queue.

In *Songs*, the queue and the search results let you select several songs with `Shift` and the arrows or `Ctrl+Space`. *Play*, *Add to the queue*, *Add to the playlist* and *Delete* act on all of them with a single announcement. A track you have already heard starts at once; if the saved link fails, it asks for it again before the next one.

| Key | Action |
|---|---|
| `F2` | Rename a playlist in *Collections* |
| `Ctrl+Alt+M` | Mute or turn on the music; *Mute the music* |
| `Delete` | Remove the song in *Playlist songs* |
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

### Audience requests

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

### Getting ready to broadcast

1. Turn on the OBS WebSocket server in *Preferences*, *OBS* category.
2. For YouTube, start the Google session and enable live streams on the channel.
3. For Restream, connect the account and create a profile: [Restream](#restream).
4. In *Profiles*, assign a different profile for horizontal, vertical or recording: [OBS profiles](#obs-profiles).

If OBS is closed, it opens it in the notification area. If the NVDA screen curtain would leave a capture black, it warns, says how to fix it and offers to change the capture method to Windows 10.

### <a id="transmitir"></a>Starting the live stream

1. Press *Broadcast live*, next to *Connect*; *Broadcast to* opens with the previous destination.
2. Choose *YouTube* or a Restream profile and press *Continue*.
3. Guyrapu checks the scene: empty, black image or muted microphone. With *TikTok* and no stream key in OBS, it says where to write it.
4. If there is a problem, *Cancel* is selected. When broadcasting to TikTok, if Restream also sends to active destinations, it confirms before starting, with its own sound and focus on *Cancel*, and suggests another profile. An error when starting appears in a dialog.
5. For YouTube, type the title, the description and the privacy; the rest is optional and is remembered. For tests, use *Unlisted*.
6. When it starts, it connects the chat and announces it.

If the connection is lost, YouTube waits without ending the live stream. Closing Guyrapu does not interrupt it and, when you open it, it recognizes it. If it was closed without a connection with a YouTube live stream open, it warns and ends it when the connection comes back, even if the application stays closed. With YouTube and TikTok, *Copy live stream link* gives both links, one below the other.

*End live stream* asks for confirmation, with *Keep broadcasting* selected. When it ends, it says the dropped frames, whether it was due to the connection, the computer or the scene, and what to change. OBS goes back to the previous profile, also if it is canceled before it starts.

### <a id="microfono"></a>Microphone

*Mute OBS microphone*, in the *OBS* menu, mutes or turns on the microphone. When you turn it on, it says which device it uses and warns if no sound comes in. It is set with *Choose a device…*, in *Audio* of the *OBS panel*.

### Recording and saving clips

With *Record while broadcasting*, in *Broadcast*, OBS records the live stream. If it cannot start, the live stream continues and a warning plays. To record without broadcasting, use *OBS* or *Recording* of the *OBS panel*.

*Save clip* saves the last 30 or 60 seconds, according to *Clips* in *Preferences*, *OBS* category. With *Allow {comando} in chat*, anyone saves a clip with `!clip` and a wait chosen there. When you stop or save a clip, it says the file name.

### Chat on video

The chat on video shows messages and gifts over the image, with a color for each person. It is added with *Add source…*, *Chat on video…*, in *Scene* of the *OBS panel*. Guyrapu recognizes as chat any OBS browser source that shows its panel, even if it has another name. In another application, such as Streamlabs, use this link:

    http://127.0.0.1:8730/chat

## <a id="panel-obs"></a>OBS panel

The *OBS panel* brings together in tabs what is done with OBS and it opens from the *OBS* menu; if it is closed, the panel opens it. Everything can still be done in OBS, and the OBS plugin for NVDA works the same.

### General

*Status* summarizes the broadcast, the recording, the scene, the microphone and the computer usage. *Show OBS* brings the window to the front from the notification area.

If OBS takes a while or stops responding, it warns and takes care of the live stream, with disconnection and reconnection sounds. The panel keeps responding and can be closed. With the live stream on air, notices do not open a dialog over the game. When it comes back, cards for commands, alerts and goals that waited more than a minute are discarded; scheduled messages and polls do not expire.

*Close OBS*, in the *OBS* menu, closes without forcing, so it does not ask about safe mode. If it is broadcasting or recording, it warns and does not close it.

*Test computer…* records for seconds with the profile in use to see whether it drops frames. If it does, it tries lighter settings and offers to save them. With the Aitum Vertical Canvas plugin, it includes the vertical canvas (the OBS video area) for both orientations. The recordings are deleted.

*Test connection…* does a private live stream on YouTube, which nobody sees and which is deleted, to know what bitrate it supports, and offers to save it. It needs the Google session.

The tests show progress in a window with a wait sound and leave the error written if they fail; they close with `Esc`. If an attempt fails because of OBS, it retries it and continues. If the session expired, it says so and explains how to start it again.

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

The *Scenes* list says which one is on air and how many sources it has. *Change scene* puts it on air and *Add scene…* creates another one; double-click changes the scene. Browsing it does not change what is broadcast.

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

The *OBS profiles* list shows each profile, its orientation and what it is used for: horizontal, vertical or recording.

- *Use this profile* switches OBS to that profile.
- *Use for…* chooses what it is used for; also in *Preferences*, *OBS* category, where *The profile OBS is using* leaves OBS as it is.
- *New…*, *Duplicate…* and *Delete profile* create, copy and delete profiles.
- *Edit settings…* changes the canvas, the output, the frames per second, the encoder, the broadcast, the recording, the clip buffer and the audio, including the monitoring listening device. The encoder prepares image and sound.
- *Prepare profiles…* creates a horizontal profile, a vertical one and one for recording, checks which settings work, assigns them and says what it did. Existing profiles do not change. It shows progress in a window, with a wait sound, and leaves the error written if it fails; it closes with `Esc`.

When broadcasting or recording without a live stream, it switches OBS to the assigned profile and at the end it goes back to the one it had. Editing the settings of an unused profile does not change the OBS profile. When changing profiles, it first matches the destination audio to the one of the profile in use, so OBS does not ask to restart.

With no profiles, it says how to create one. *New…* creates the profile and opens its settings. In the list, `Delete` removes, `Enter` opens the settings and the Applications key opens a menu with the same actions as the buttons.

### Broadcast

*Broadcast live* opens *Broadcast to*, the same as the button in the main window, and *Restream…* opens the Restream window. During the live stream, *End live stream* ends it the same way, including the YouTube live stream.

### Audio

The *Audio sources* list shows each source with its status and its filters, and says so if there are none. The buttons act on the chosen source:

- *Mute* mutes or turns it on.
- *Test level* says every five seconds whether the level is right, low or high, or whether it is clipping, until you press *Stop test*.
- *Filters…* turns on noise suppression, the noise gate and gain. If OBS already had one, that one is used.
- *Listen* lets you hear the source with its filters through the OBS monitoring device. Use headphones to avoid feedback.
- *Choose a device…* sets the microphone.

### Recording

*Begin recording* and *Stop recording* record without broadcasting. *Pause recording* pauses the recording or warns like the menu command. The *Recordings and clips* list brings together the recordings and the clips, from newest to oldest. Double-click opens the recording. The context menu opens the file or its folder, copies the path or removes it from the list without deleting it. If OBS converts the recording to MP4, the list shows the MP4.

## <a id="restream"></a>Restream

Restream sends a broadcast to several platforms. Its window, *Restream…* in *Broadcast*, has four tabs.

### Account

Shows the connected account and its destinations; it lets you connect it, authorize it or disconnect it.

### Destinations

Lists the channels with their platform; the disabled ones say so at the end. *Add destination…* opens Restream in the browser or adds a manual one with server and key. The context menu turns it on or off, copies its link or opens it, changes its title or name and deletes it. With no account or no destinations, it says how to connect it or add one.

### Profiles

A profile saves destinations and orientation, and appears in *Broadcast to*. Buttons: *New profile…*, *Edit…*, *Rename…*, *Duplicate* and *Delete*. With no profiles, it says how to create one. In the profile:

- *Orientation* is *Horizontal*, *Vertical* or *Horizontal and vertical at the same time*.
- *YouTube, the channel of your Google session* adds it with the live stream it creates with the typed data.
- *Chat that Guyrapu reads* chooses which chat is read with YouTube and TikTok; *YouTube and TikTok*, in new profiles, reads both.

### Horizontal and vertical at the same time

With *Horizontal and vertical at the same time*, the horizontal goes to YouTube and the vertical to the other destinations, such as TikTok. The profile must include YouTube, whose channels are turned off during the live stream.

The Aitum Vertical Canvas plugin is required, which is downloaded from github.com/Aitum/obs-vertical-canvas/releases and installed with OBS closed. The first time it adds the «Guyrapu» output; if OBS is open, it says so, closes it and opens it.

Before broadcasting, Guyrapu copies the vertical versions of the scenes to the vertical canvas. During the live stream, when you change scenes, the vertical switches to the vertical version of that scene or, if there is none, it says so once. If it is interrupted, a warning sounds, the horizontal continues and it retries every 30 seconds and warns when it comes back. *End live stream* stops both.

### Events

*Show* chooses upcoming events, live or the history. *Event detail* shows status, times, destinations and description. The context menu copies links or information, offers *Open live* and adds the statistics to the detail. If there are no events, it says so.

### Warnings during the live stream

With a Restream profile, it warns with its own sound when it stops receiving the OBS signal or recovers it, when it is weak or a destination disconnects or comes back.

## Camera framing

If the current scene has a camera, Guyrapu says how many faces there are and whether the person is centered, far away, sideways or outside the edge. It also says whether light is missing or there is backlight, and whether the image froze. Left and right are said as the movement you have to make: «Move to your left.». The image is analyzed on the computer and is not sent anywhere.

The commands are in the *OBS* menu:

- *Announce camera framing* says the framing. Twice in a row, it starts the guide with beeps, which sound from the side you have to move to, higher for up and lower for down. In the center a confirmation sounds.
- *Notify when the face leaves the frame* warns with a sound when the face stops being seen and with another when it is seen again.
- *Show or hide the camera* hides the camera from the scene without turning off the device.

In the *Scene* tab, the context menu of the camera offers *Camera background…*. It removes, blurs or changes the background behind the person for an image or a video, from the Guyrapu gallery or your own, and says how it ended up.

In *Preferences*, *Camera* category, you choose the OBS camera, the guide sound and whether left and right are inverted.

## Interaction

The *Interaction* window shows what the audience sees and hears in the live stream. It opens with *Open Interaction…*, in the *Interaction* menu, or `Ctrl+Shift+A`, and remembers the last page. `F1` or *Help* opens its help.

*Commands* brings together what the audience types, *Alerts* what happens in the live stream and *Scheduled messages* what appears on its own every so often. Then come *Polls*, *Questions*, *Goals*, *Media*, *Styles* and *Blocked words*.

### <a id="contenido"></a>Content

Fields common to *Commands*, *Alerts* and *Scheduled messages*:

| Field | What it does | Default |
|---|---|---|
| *Text* | What appears. |  |
| *Show in* | *Video*, *Chat*, *Chat and video*. |  |
| *Media item* | File from *Media* or *None*. |  |
| *Seconds on screen* | Duration on the video. |  |
| *Style* | Appearance. |  |

Text or a media item is required; for the chat, up to 200 characters.

| Variable | Is replaced by |
|---|---|
| `{usuario}` | Author. |
| `{contador}` | Times they responded. |
| `{texto}` | What they wrote after that. |
| `{cantidad}` | Amount of the Super Chat or gift. |
| `{regalo}` | Name of the gift. |

### <a id="comandos"></a>Commands

Commands respond to what the audience types with a card on the video and a text in the chat that the voice reads. To create one:

1. In *Commands*, press *Add*.
2. Type the *Word* and the *Text*.
3. Choose *Show in* and press *OK*.

Guyrapu announces «Command added». `F2` says how many it answered and which was the last one. Common fields: [Content](#contenido).

| Field | What it does | Default |
|---|---|---|
| *Word* | Keyword. |  |
| *Location* | *At the beginning of the message*, *Anywhere in the message*. |  |
| *Alias* | Other words, with commas. |  |
| *Permission* | *All*, *Moderators only*, *A list of names*, *Shortcut only*. |  |
| *Wait between uses (seconds):* | Time between replies. |  |
| *Wait per person (seconds):* | Time per person. |  |
| *Shortcut* | *None* or `Ctrl+Alt+Shift` and 1 to 9. | *None* |

With a *Shortcut*, it responds from any application; with *Shortcut only*, it does not respond to the chat and only to that key. Without text and with *Media item*, it plays a sound without a card; copy the file into *Media* first.

*Pause commands*, in the *Interaction* menu, or `Ctrl+Alt+Shift+C`, stops all of them. The audience list is edited like any other command, which chooses whether it appears.

| Command | What it does | Default |
|---|---|---|
| List | Shows the commands. | `!commands`; `!comandos` in Spanish and Portuguese |
| Music | Lets the audience request songs. | `!music`, `!musica` and `!cancion` in Spanish and Portuguese; off |

The music one accepts a link or a name, searches for the video, adds it to the queue and replies with the title. In *Preferences*, *Music*, *Audience requests* it is limited to videos up to 10 minutes, no live streams, scheduled or playlists, one per person every 120 seconds, with its wait and permission.

The streamer removes it from *Music*. If it is not added, Guyrapu warns with the reason and, if the reply check box is selected, replies in the YouTube chat.

### <a id="alertas"></a>Alerts

Alerts show an image and a card on the video and a text in the chat, which Guyrapu writes and the voice reads, for a Super Chat, membership, follower or TikTok gift. To create one:

1. In *Alerts*, press *Add*.
2. Type the *Name*, choose the *Event* and type the *Minimum amount*.
3. Type the *Text*, choose an image in *Media item* and *Chat and video* in *Show in*.
4. Press *OK*.

*Results* says «The alert Thanks for the Super Chat responded». Fields and variables: [Content](#contenido).

| Field | What it does | Default |
|---|---|---|
| *Name* | Its name. |  |
| *Event* | *Super Chats and gifts* or another. |  |
| *Minimum amount* | Amount to trigger it. |  |
| *Permission and cooldown* | Permission and frequency. |  |

| Option | What it does | Default |
|---|---|---|
| *Notify when shown on video* | The voice says «Alert Thanks for the Super Chat on video, from Ana.». | Cleared |

### <a id="mensajes-automaticos"></a>Scheduled messages

Scheduled messages appear on their own every so often. With the Google session started and a YouTube live stream connected, the audience sees the image and the text on the video. The text appears in the chat and the voice reads the message. To create one:

1. In *Scheduled messages*, press *Add*.
2. Type the *Name* and the *Text*.
3. Choose an image in *Media item* and *Chat and video* in *Show in*.
4. Type the *Minimum interval, in minutes* and press *OK*.

`F2` says what is on the video. Common fields: [Content](#contenido).

| Field | What it does | Default |
|---|---|---|
| *Name* | Its name. |  |
| *Minimum interval, in minutes* | Time between messages. |  |

You can also duplicate, sort, preview, export and import them. The video ones enter with an animation in OBS, stay for their seconds, appear one at a time and respect *Chat messages in between*.

YouTube blocks links: type the user name. If it returns an error, the messages stop and Guyrapu warns once. `Delete` removes the chosen message.

### <a id="encuestas"></a>Polls

Polls collect votes: you type the question, the options and the duration, choose *Video* and start the poll from *Interaction*. The audience sees it with the votes and the time, and votes with `!1` or `!2` from any chat. `Ctrl+Alt+Shift+I` reads the poll and `Ctrl+Alt+Shift+E` closes it early. The voice says «10 seconds left in the poll.» and «Uno is in the lead with 3 votes.» when the leader changes.

| Option | What it does | Default |
|---|---|---|
| *Notify when 10 seconds remain and when the leader changes* | Silences these notices. | Selected |

### <a id="preguntas"></a>Questions

The audience leaves questions with `!pregunta` or `!q`, one per person. *Questions* shows the queue up to date. Select it and press *Show on the video*: it appears in the card. `Ctrl+Alt+Shift+R` reads the first one in the queue. You can mark it as answered, delete it or clear the queue. Each question has its own style.

### <a id="metas"></a>Goals

Goals follow the progress of the live stream: they count likes, followers, members, gifts or Super Chats, with your target, style and celebration. When they are reached, a sound plays and the audience sees the card; the fixed progress, «Followers: 12 of 50», updates on its own.

The voice says «Goal Followers: halfway, 25 of 50» and, at 90 percent, «Goal Followers: close to the target, 45 of 50». TikTok like goals follow their number, including the ones that arrived before you connected the chat.

| Option | What it does | Default |
|---|---|---|
| *Notify at halfway and near the target* | Silences these notices. | Selected |

### <a id="medios"></a>Media

The *Media* folder is next to the application; *Open folder* opens it in File Explorer. Copy there an image (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.gif`), a video (`.mp4`, `.webm`, `.mov`, `.mkv`) or a sound (`.wav`, `.mp3`, `.ogg`, `.m4a`) and it appears when you come back to the page. *Listen* plays the media item and says its name and description; pressing it again or `Esc` stops it. The audience hears or sees it if a command or an alert shows it on the video.

*Describe image* asks the artificial intelligence for a sentence about the image or GIF, so that `F2` and the list say what the audience sees. Sounds and videos are matched in volume when added. *Volume of the media in the video* balances them with the voice and the game. The *Volume* of sounds and videos, in *Add media* or *Edit media*, goes from 0 to 200 and adds to the matching and the general volume; *Listen* uses it.

*Create command* opens the dialog with that media item and a suggested name; when you accept, Guyrapu says «Command added» and it remains in *Commands*. You can add, edit, duplicate, export and import media items; *Delete* also deletes the file.

### <a id="estilos"></a>Styles

Styles define the font, colors by name, background, area and animation of the messages on the video. In *Styles* you can create, duplicate, export and import them. Press *Set as default…* on a style to use it in commands. Each style can be the default for scheduled messages, commands, alerts, polls or goals, and each item uses the one for its type. *Test*, here and in *Scheduled messages*, builds the card off air and says where it appears, how much space it takes and whether it has font or contrast problems.

### <a id="palabras-bloqueadas"></a>Blocked words

Blocked words are hidden in the name and the text of the audience shown by command replies. For example, `spam` becomes `***`. Text made almost entirely of symbols is not shown.

### <a id="probar-sin-directo"></a>Test without a live stream

*Test without a live stream…*, in the *Interaction* menu, and the *Test without a live stream* button rehearse without going on air. You cannot open it with a live stream connected. With OBS closed, a dialog warns that what goes to the video will not be seen and offers *Open OBS*, *Continue without OBS* or *Cancel*.

In *Platform* you choose YouTube or TikTok. *Type*: on YouTube, *Message*, *Super Chat*, *Membership*; on TikTok, *Message*, *Gift*, *New follower*, *Likes*, *Shared live streams*. YouTube also shows *Role*: *Public*, *Moderator*, *Channel owner*. You type the author and what the type asks for, and press *Send*.

`Ctrl+Shift+F2` or *Describe how it looks* ask the artificial intelligence to describe how what you last sent ended up on the video, even if it is not on screen.

*Results* keeps for each send the time, what you sent and the response. For example: «The command !hola responded.», «The alert Thanks for the Super Chat responded.», «Vote counted in the poll», «Question added to the Questions page.» or «The goal advanced to 12 of 50.». If nothing responds:

- «no command or alert uses that message» or «no alert uses that event», when there is no match.
- «the command … is in cooldown, seconds left», or the same for an alert.
- «the command … is only for …», if the permission excludes the author; «the command … is paused» or «commands are paused», if they are stopped.

What goes to the video is seen in OBS as in a live stream, without posting in the chats or the voice reading it. When you close it, the rehearsal ends and what was left is discarded.

### Global shortcuts

The global `Ctrl+Alt+Shift` shortcuts of the interaction work even when the focus is in another application. They pause, skip and clear what appears on the video.
 They mute the media and turn on panic mode. They turn scheduled messages on or off and pause commands. They close the poll, read the next question and say the interaction status. They are in the table [Keyboard shortcuts](#keyboard-shortcuts), in the family *Live interaction*.

## <a id="descargas"></a>Downloads and history

The *Download manager* saves videos, audio or YouTube playlists in MP4, WebM, MP3 or M4A, two at a time. It stays in the Downloads folder, next to the application. The *Live stream history* saves what you watched by platform.

### Downloading

1. Open *Download manager* with `Ctrl+Shift+D`.
2. Search in *Search on YouTube* and press `Space` on a result to play it in the music without downloading it.
3. Press *Show more*: it can always be reached with `Tab` and says when there are no more.

NVDA names the results and downloads lists. If a download does not advance in two minutes, Guyrapu stops it and warns with an error; *Retry* resumes it. If the connection was lost, the error says so without a code. If they fail, use *Update yt-dlp…*, in the *Tools* menu.

### Viewing the history

It has one tab for YouTube and another for TikTok. Each list has a context menu. An empty tab says there are no entries for that platform.

## Spoken status

*Announce status*, in the *Voice* menu, summarizes the connection, the live stream, the viewers, the messages read and the donations with short and consistent sentences. With YouTube and TikTok, the viewers are from both platforms. It is chosen in *Preferences*, *Status (F2)* category. Twice in a row, it opens *Session status*, with one piece of data per line.

In *Preferences*, *What F2 says* is a single list with check boxes.

| Key | Action |
|---|---|
| `Up Arrow` / `Down Arrow` | Move through the list |
| `Space` | Select or clear the row |

With `F2`, it says what part of the frames of the last minute was seen with delay, which is seen stuttering, even if there are no overload notices. `Ctrl+Alt+Shift+I` says the interaction: poll with votes, battle, goal, what is seen on the video and how many questions are waiting. If there is nothing, it says so.

## <a id="ia"></a>Asking the AI

An artificial intelligence looks at an OBS capture and describes what is seen, such as a source in black. It needs OBS open and a provider key.

### Preparing the query

1. In *Preferences*, *Artificial intelligence* category, choose the provider (Google Gemini, OpenAI, Anthropic or OpenRouter), the key and the model.
2. When the models are updated, it tests the chosen one with your key and warns if it does not respond or is paid.

The key stays in the Windows Credential Manager. If the format is not the expected one, it warns and offers to use it anyway.

### Asking

1. Open *Ask the AI about the picture…*, in the *Artificial intelligence* menu.
2. With *Add screenshot*, choose a scene, a source or the frame of the player, with OBS open or closed.
3. Type the question in *Message*.

| Key | Action |
|---|---|
| `Ctrl+F2` | Describe the scene with short sentences |
| `Ctrl+Shift+F2` | Quick query: sends the scene and reads the response |
| `Ctrl+C` | Copy the chosen message |
| `Ctrl+S` | Save the conversation |

*Quick AI question* sends the scene and reads the response without opening windows; with OBS closed it describes the frame of the player and in audio-only mode it says there is no picture. If it is canceled, it warns.

The conversation has a context menu. *Save conversation…*, in the menu of *Conversation*, saves everything to a text file. The AI quotes the text of signs, alerts and the chat on the video exactly as it is written. With models that allow it, the responses are more consistent.

The capture and what you type go to the provider; the first send asks for confirmation. A black capture, such as the one from the NVDA screen curtain, is not sent: change the capture method in OBS to Windows 10.

## <a id="aplicaciones-ia"></a>AI apps

An AI application on this computer, such as Claude Code, queries and operates Guyrapu as its user would, and Guyrapu announces every change. Unlike «Ask the AI», this application reads the status and the manual and can act on OBS and the settings.

1. Open *Preferences*, *AI applications* category.
2. Turn on *Allow an AI application on this computer to use Guyrapu*.
3. Choose the application in *AI application* and press *Copy configuration* to paste it into that application.
4. Press *Open the request log* to see what it requested.

| Option | What it does | Default |
|---|---|---|
| *Allow an AI application on this computer to use Guyrapu* | Opens the channel for the application to use Guyrapu. | Cleared |
| *View only: the AI application cannot change anything* | The application can only read. | Cleared |
| *Add sources and change what they capture while transmitting* | Allows those changes in the on-air scene. | Selected |
| *Notify changes made by the AI application* | Choose *With sound and text*, *Sound only* or *Do not notify*. | With sound and text |

| Area | What it can do |
|---|---|
| Status and manual | Read the status of Guyrapu and the installed manual. |
| Scenes | List, describe, create, rename, duplicate and delete them, and change scenes, also on air. |
| Sources | Add window, game and screen captures, images, media, web pages and text; delete and rename them, change what they capture and transform them. |
| Layouts and arrangements | Apply factory or saved layouts and undo them; save the arrangement of a scene with a name and apply it later. |
| Audio | View audio sources, mute them, change the volume, apply microphone filters, choose microphone and monitoring, and say whether there is a signal. |
| Camera | Add a camera, say whether it is seen black, view and change the virtual background and say how it ended up. |
| View the scene | Look at scenes as an image; if it cannot see images, ask the AI from *Preferences* for a text description, using its quota; read the OBS profile without the stream key. |
| OBS profiles | Read and change resolution, frames, encoder, bitrate, audio and recording as in the profiles window, without changing the key or anything on air. |
| Guyrapu settings | Read and change settings as in *Preferences*: voices, live stream notices, reading format, queue, music requests, YouTube live stream creation, download numbering, AI and its provider and model, camera and OBS clips. |
| Problem reports | Build a report without personal data or audience text and publish it on GitHub only with approval. |

The stream key is never disclosed. With *View only: the AI application cannot change anything* turned on, the application changes nothing. It can only add sources and change what they capture on air if that option is turned on; a source added to the on-air scene enters hidden until it checks what it shows. Each notice says which application did it.

To know what it can do, ask the AI application, for example «What can you do with Guyrapu?». It answers with this section.

## Google session

The Google session lets you moderate, write in the chat, comment on videos and create the YouTube live stream. Without it, everything else works.

1. Open *Preferences*, *YouTube* category.
2. Press *Sign in* and authorize in the browser.

The YouTube and Restream sessions are saved encrypted with your Windows account: if you copy the application folder to another computer, start them again. The daily YouTube quota is shared. The estimated quota is updated once a week with the costs published by Google. To have your own, see the [API setup guide](../CONFIGURACION_API.md).

## <a id="preferencias"></a>Preferences

*Preferences…*, in the *Tools* menu, brings together the configuration by categories. Changes are applied when you press *Save*. Each category is prepared the first time you choose it, so the window opens faster. Preferences are saved in `config.ini` and `sounds.ini`, in the `data` folder next to the application.

| Option | What it does | Default |
|---|---|---|
| *Language* | Interface language, applied on restart. | According to Windows |
| *Update channel* | Offers only stable versions or also beta. | Stable |
| *Also show important notices in a message box* | Shows the result of what you do in a dialog. | Cleared |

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
| `Ctrl+Shift+A` | Scheduled messages |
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
| `Ctrl+Shift+2` to `Ctrl+Shift+9` | Read from the second to the ninth from the end |
| `Ctrl+Shift+0` | Read the tenth from the end |

The two filter shortcuts use the keys to the right of zero and move through the chat list in menu order, wrapping at both ends. On a Spanish keyboard they are `Ctrl+Shift+'` and `Ctrl+Shift+¡`; on a United States keyboard, `Ctrl+Shift+-` and `Ctrl+Shift+=`.

| Option | What it does | Default |
|---|---|---|
| *Use chat shortcuts in any application* | The shortcuts work with another application in the foreground. | Cleared |

If another application already uses one of these combinations, a tone sounds and Guyrapu says which one.

## Updating

The update dialog looks for a new version, shows what is new and installs it. It opens with *Check for updates…*, in the *Help* menu.

1. Read what is new and confirm the installation.
2. Press *Open the page* to see it on the web.

Guyrapu closes and opens again in about a minute, and keeps the `data` folder, the downloads and your own sounds. If the new version does not open, it recovers the previous one on its own. *Update channel*, in *Preferences*, *General* category, chooses between stable and beta versions.

## Common problems

The usual problems and what to do in each case.

### No voices

Add a voice in *Settings, Time & language, Speech*, or choose the OneCore engine in *Preferences*, *Voices* category. Windows 11 neural voices do not appear in SAPI 5.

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
