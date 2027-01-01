<!-- original: es/CHANGELOG.md c4a461e242127548bf29634ea7a1f3cad554ab48 -->
# What's new in Guyrapu

This is a translation of the Spanish original, made with artificial intelligence. If you find an error, report it at https://github.com/miguel-cinsfran/guyrapu/issues. See the [original in Spanish](../es/CHANGELOG.md).

## 3.0.0 beta 12, unreleased

Guyrapu has a new look in all its windows and a wizard that gets everything ready the first time. It can also write in the TikTok chat and install OBS.

### New

#### First steps

- The *Initial setup wizard* opens the first time and sets up the voice, reading, accounts and OBS. Each step can be skipped, and it is also in *Help*.
- The *Recommended* path lets Guyrapu choose almost everything, and *Step by step* asks about each thing.
- The wizard installs the natural voice recommended for the computer with one button, reads a sample message and tests the microphone.
- *Install OBS…*, in the *OBS* menu, downloads OBS, installs it and leaves it configured to broadcast.
- The final summary says what is missing, with a button that takes you to fix it, and the keys to get started.

#### Appearance

- All windows have a new look, with a font designed for low vision. Light or dark mode follows Windows.
- A column in the main window brings together the buttons of the other windows and the voice buttons. It is a single `Tab` stop and is navigated with the arrow keys.
- The notices that only the screen reader said also appear for a few seconds in the window. They are turned off in *Preferences*, *General* category.
- The live stream video is shown or hidden with a button. In a new installation it is shown if no screen reader is open.
- While it waits for a live stream to respond, the main window says "Connecting".
- The windows remember their size and position.

#### Guy

- Guy, a bellbird, lives in the column and is also the Guyrapu icon. It shows how the live stream is going and reacts to gifts, followers and goals.
- It never makes a sound on its own while broadcasting or recording. The *Guy* category in *Preferences* decides whether it is shown, how it moves and how it sounds.

#### Search and move around

- *Search Guyrapu*, with `Ctrl+Shift+B`, finds any command or option with a few letters and says its shortcut.
- *Search for an option…*, with `Ctrl+F`, does the same inside *Preferences*.
- *Recent notifications*, with `Ctrl+Shift+N`, keeps the latest notices so they can be read or copied again.
- `F6` also reaches the column and, in *Music*, moves between collections, songs, the queue and the buttons.
- *Music* and the *OBS panel* can stay open while the main window is used. You switch from one window to another with `Alt+Tab`.

#### Chat

- The *Message* box also writes in TikTok live streams. You sign in only once, in the *TikTok* category of *Preferences*.
- With YouTube and TikTok connected, *Send to* chooses one network or all of them.
- *Reply to*, in the menu of each message, writes the mention and chooses that person's network.
- The voice reads payments with the currency name, such as "20000 guaraníes".

#### Chat on video

- The audience can see the chat in three layouts: *Cards*, *Subtitles* and *Bubbles*. Each one comes with a description of how it looks, and the change reaches OBS at once.
- Custom layouts are chosen in the same list in *Preferences*, *OBS* category.
- In a new installation, the notice style matches the chat layout.
- Polls are shown with one option per line, a bar with the votes for each one and how to vote. Goals also have their bar.

#### OBS

- The *OBS panel* starts by saying whether it is broadcasting, where to and since when, with the scene, the microphone and the recording.
- The *Broadcast* tab explains what each button is for.
- A meter shows the microphone sound, and a written notice appears if five seconds pass in silence.
- The *Status* list puts what needs attention first, such as little space to record.
- If OBS has no microphone, *Choose a device…* offers to add the Windows one.

#### Music

- The *Music* window shows what song is playing and how far along it is, with buttons to pause, change song, repeat, shuffle and adjust the volume.

#### Voices

- Windows natural voices (Dalia, Jorge, Elvira and Álvaro) are installed from *Manage voices*, on Windows 10 and 11.
- *Use this voice* makes the chosen voice the main voice, also when installation finishes.

#### AI applications

An AI application on the computer can do more things, and connects with a button in Claude Code, Codex, opencode, Claude Desktop and Cursor:

- Know what is happening in the session and control the music.
- Create, change and delete commands, alerts, scheduled messages, polls and goals.
- Start and close a poll, and read the votes.
- Look at, create and test layouts of the chat on the video, and describe how they look.
- Turn off sounds and choose what `F2` says.

### Changes

- The menu bar is hidden and appears with `Alt`. The *Always show the menu bar* option, in *Preferences*, *Interface* category, keeps it fixed.
- The *View* menu is called *Navigate* and only takes you from one part of the window to another. Shortcuts do not change.
- The announcements moved to the *Voice* menu, *Describe OBS scene* to the *OBS* menu and *Recent notifications* to *Tools*. Artificial intelligence has its own menu.
- *Test computer…* and *Test connection…* are on the *Broadcast* tab of the *OBS panel*.
- In the *Download manager*, *Add to the queue* is called *Download*, with format and quality next to it.
- Each *Interaction* page shows five buttons at most. The other commands are in *More actions* and in the Applications key menu.
- The menus of lists show only what works for the selected item, with *Delete* always at the end.
- In *Music*, `Alt+S` goes to *Collections*.
- The *Preferences* categories are grouped by topic, and the window does not change size when switching from one to another.
- Guyrapu only installs updates signed by its author and never goes back to a previous version.
- The manual has a table of contents and can also be read in dark mode.
- The application and its windows open faster, and it uses less processor time when idle.

### Fixes

- If a message cannot be sent, the text goes back to the box. If TikTok accepts it but does not show it, Guyrapu warns.
- The chat of a TikTok live stream with an age restriction, or just started, is read from the first moment.
- With a live stream connected, the link is reached with `Tab` to read or copy it.
- With a Windows contrast theme, all text and buttons can be read.
- The menu opened with the Applications key appears next to the selected row.
- The *Save* button in *Preferences* also saves the YouTube and artificial intelligence keys just typed.
- Messages that only have emojis show in the chat list.
- If Windows blocks the camera or microphone, Guyrapu says so and explains where to allow it.
- An invalid name is reported without closing the box or losing what was typed.
- A request to OBS does not interrupt another one that has not finished yet.
- When a media item is renamed, the commands, alerts and goals that use it keep it. When it is deleted, Guyrapu says how many use it.
- Songs in a YouTube playlist go from one to another without silence in between.
- Guyrapu warns before downloading a Phonon voice that the processor does not support.
- When a box opens, the screen reader starts with the first field, without reading all the labels first.
- In *Restream*, `Shift+F10` opens the menu of a destination or an event only once.

## 3.0.0 beta 11, December 2026

An AI application on the computer can check and control Guyrapu. OBS layouts support a background, web pages can be added and the active window can be captured, and *Report a problem…* builds a report for GitHub.

### New

#### AI applications

An AI application on the computer, such as Claude Code, can control Guyrapu from the *AI applications* category in *Preferences*. These are the actions it offers:

- Read the status of the application and the manual.
- View, describe and look at OBS scenes as an image, with a description from Guyrapu's AI if it cannot see images.
- Create, duplicate, rename and delete scenes, and add, remove and transform sources, as well as change what they capture.
- Apply saved layouts and arrangements, with undo.
- Handle audio, the microphone, monitoring, the camera and its virtual background.
- Change the settings of an OBS profile and those of Guyrapu: voices, events, reading, queue, music, live stream, downloads, AI, camera and clips.
- Build a problem report.
- When asked what it can do with Guyrapu, the AI app answers in a few sentences with what the manual says.

New sources in an on-air scene enter hidden until what they show is checked, and the *Add sources and change what they capture while transmitting* check box decides whether it can change what they capture. The AI application never touches the stream key. The notice for each change names the application that made it, and there is a choice to notify with sound and text, with sound only, or not at all.

#### OBS

- *Web page…* appears in *Add source…*.
- A layout background supports an image, a video or a source that covers the video behind the rest.
- The *Window capture that follows the active window* check box shows the application in use or the full screen.
- `Ctrl+Alt+Shift+D` applies the last layout again, and *Keep layout of the on-air scene* returns whatever moves in the on-air scene to its place.
- *Save arrangement…* and *Camera background…* are on the *Scene* tab.
- The live stream status says what part of the last minute's frames was delayed.

#### Help

- *Report a problem…* builds a report without personal data or what the audience writes, and opens it on GitHub, copies it or saves it.

#### Interaction

- In *Test without a live stream…*, `Ctrl+Shift+F2` and *Describe how it looks* describe how what was last sent ended up looking in the video.

### Changes

- *Status (F2)* and *Live events* in *Preferences* are lists navigated with the arrow keys.
- Phonon voices have a more varied intonation.
- *Split in two* leaves both parts together vertically, and in *Picture-in-picture* the camera goes in the corner of the game.
- With capture that follows the active window, captures always stay in the same place.
- Any browser source that shows Guyrapu's panel counts as chat on the video.
- If another application moves the sources, Guyrapu stops keeping the layout and warns about it.
- A `config.ini` value outside the allowed range is corrected to the nearest one.
- The manual and these release notes are rewritten, shorter and with options in tables.
- Window text is larger, the size Windows 11 uses.
- Guyrapu closes right away: it no longer waits a few seconds before closing.

### Fixes

- Phonon voices do not click at the start of each message and read "$ 5" as "5 dollars".
- In *Sounds*, marking with `Space` after searching by the letter works.
- When moving a source with the arrow keys, where it ended up is heard.
- The chat strip, its size and undo work even if the video chat has a different name.
- Resizing a source with a frame works.
- A temporary YouTube error when sending an automatic message no longer turns them off: it tries again in a minute, and they only turn off after three failures in a row.

## 3.0.0 beta 10, November 2026

Notices and music requests.

### New

- *Notify the first join immediately* announces the first person on TikTok even when joins are grouped.
- *Test without a live stream…* without OBS warns and offers *Open OBS* or *Continue without OBS*.
- `!music` command, alias `!musica`: requests a song by link or name and adds it to the queue. It is enabled in *Commands*.
- *Audience requests*: when they play (at the end, before the rest or right away) and limit per person and total.
- They are not repeated and reply in the chat if they are not added.
- *Commands* filter in the *Chat* menu for messages that request a command.

### Fixes

- After an OBS interruption, alerts longer than a minute do not appear together.

## 3.0.0 beta 9, November 2026

Fixes in Preferences and Phonon.

### Fixes

- *Preferences*, *Reading* page no longer gives an error in the packaged application.
- Computer without Phonon voices: notice of the reason and Windows voice without closing it.

## 3.0.0 beta 8, November 2026

Notices, volume and music attenuation.

### New

- Polls at ten seconds and goals at half and near the target.
- Check box to silence notices in polls, goals and alerts. Alerts say what was shown.
- TikTok like goals with their number and previous likes.
- Volume per medium and *Listen* with the live stream's matching and volume.
- *Create command*, in *Media*, with medium and suggested name. It remains in *Commands*.
- Music lowers on its own with a voice or a medium, with check boxes in *Preferences*.

### Changes

- Wider sliders for voices, music and media.

## 3.0.0 beta 7, November 2026

New pages and commands with options.

### New

- Commands with the word anywhere, aliases, permission, waits, `Ctrl+Alt+Shift` shortcut from 1 to 9 and *Shortcut only*.
- Media from Media in commands and scheduled messages. Alerts write in the chat.
- *Results* of *Test without a live stream* with a response per send and a reason if there is none.
- Media folder with *Open folder*, images, GIFs, videos and sounds. Previous ones move by themselves.
- `F1` and *Help* open the manual in each page's section.
- Empty lists say what appears and how to add the first one.

### Changes

- Pages (*Commands*, *Alerts*, *Scheduled messages*) and then *Polls*, *Questions*, *Goals*, *Media*, *Styles* and *Blocked words*.
- *Triggers* becomes *Alerts*. What belongs to commands, words or shortcuts stays in *Commands*.
- Shared *Content* in commands, alerts and messages: *Text*, *Show in:*, *Medium*, *Seconds on screen:* and *Style:*.
- Command and alert boxes in two columns and at 768 pixels.

## 3.0.0 beta 6, November 2026

Interaction brings together live stream automation and new voice engines.

### New

#### Interaction

- *Interaction* window (`Ctrl+Shift+A`): scheduled messages, commands, polls, questions, alerts, goals, media, styles and blocked words.
- Scheduled messages: destination chat, video or both, duplicate, reorder, listen, export, import, animation in OBS and `F2`.
- Commands answer on video and YouTube. `F2` with how many and which was last. Pause with `Ctrl+Alt+Shift+C`.
- Editable audience command list, with `!commands` and `!comandos`.
- Polls: question, options, duration and destination. Votes `!1` and `!2`. Close with `Ctrl+Alt+Shift+E` or at the time limit.
- Questions with `!pregunta` or `!q`. Queue in *Questions*. Reading with `Ctrl+Alt+Shift+R`.
- Alerts by commands, events, TikTok gifts, words or emojis. Medium or card and `Ctrl+Alt+Shift` shortcut.
- Like, follower, member, gift or Super Chat goals. Sound, card and fixed progress.
- Media: images, GIFs, videos and sounds, description, duration, preview listen, *Describe image* with AI and overall volume.
- Video styles: create, duplicate, export, import, defaults by type and *Test* with source and contrast.
- Blocked words in command names and texts. Texts with almost all symbols hidden.
- *Test without a live stream*: rehearsal of messages, Super Chats and gifts and view in OBS of responses.
- `Ctrl+Alt+Shift` shortcuts: pause, skip, clear video, mute media, panic mode, scheduled messages and status.

#### Chat

- *Search chat* and *Chat participation*: messages, gifts, Super Chats and summary.
- *Translate chat* with the original language at the end.
- YouTube Super Chats and stickers according to their amount, with three TikTok gift sounds.
- Commands and votes with their own reading. Off by default, not read.
- TikTok: decorative names as normal text, follower announced once and no repeated comments on reconnecting.
- Notice of discarded messages with the list and `F10` to speed up the voice.

#### Voices and sounds

- Phonon and Piper as engines in *Preferences, Voices*. Secondary voice with another engine, *Test voice* with all, local language and failure re-read with Windows.
- Chat audio output with Phonon or Piper. *Voice* menu without submenu.
- "Song finished" to "End of the music queue". "Song changed" check box, off in new installations.
- Waits with sound while they last and success or error at the end. Different from disconnected.
- More Piper voices (Daniela, Claude, female Sharvard) with license and *Voice licenses*.
- *Manage voices* like *Music*: engine, *Search voice* and list, cancellable batch installation, voice quality and age.

#### OBS panel and broadcasting

- *Broadcast live* and *End live stream* from the panel like the buttons. *Pause recording* warns if there is no recording.
- Slow or unresponsive OBS: notice and the live stream continues. On air, notices without a box.
- YouTube lost: notice on closing and ending on returning, even if the application is closed. *Copy live stream link* copies both.
- NVDA screen curtain that would leave a capture black: notice and Windows 10 method.
- *Recordings and clips*: sound at the end, search while typing and double press. Scenes too.

#### Music

- Several songs with `Shift`, `Ctrl+Space` or `Ctrl+A` to add or remove them together. *All songs* with *Add all to the playlist*.
- Multimedia keys with queue and Windows media panel. It is disabled in *Preferences*.
- `F2` renames the list, repeating a YouTube song is instant and a song that does not open asks for a link before being skipped.

#### Artificial intelligence

- *Add screenshot* of the player frame with OBS open or closed, `Ctrl+Shift+F2` without OBS and notice in audio only.
- `Ctrl+S` or the menu save the conversation as text. `Ctrl+C` copies the message.
- Literal quote from the image and more even responses between queries with the models.

#### Accessibility and lists

- Buttons and lists with loading or waiting can still be reached with `Tab` and say their state in the windows.
- Context menu with the key for each action, unavailable ones explained and `Shift+F10` in comments.
- Link field with chat connected: read with `Tab` and changed on disconnecting.
- Lists with sound at the end and search while typing: *Sounds*, *Recordings and clips*, *Recent items*, AI and History.
- `F1` opens the manual in the section. Fixed shortcuts in *Preferences* unchanged.
- Tests and summary of the profiles assistant close with `Esc`.

### Changes

- Command, alert, goal and scheduled message boxes with *Type:* and *Show in:*.
- "Fill the video" becomes "Stretch to the video".
- *Create vertical version*, *Test computer*, *Test connection*, *Open live*, *Open the page* and *Mute the music* are shorter.
- Volume matching box with *Do not ask again* instead of a check box.
- Wider boxes, buttons in a row and wider sliders.
- Player reconnects on its own if the video and audio process crashes.
- Focus on the first useful control when opening history, OBS, Restream or settings.
- NVDA says the name of results and downloads in the Download manager.
- Download stopped for two minutes: error and *Retry*. Without connection, without code.
- *Show more*, *Load more* and *Reload comments* with `Tab` and notice when there is no more.

## 3.0.0 beta 5, November 2026

The sounds changed and have to be learned again, by families and with files from a theme of their own.

### New

- OBS notices between disconnection and reconnection, in the application's language.
- More notices with sound: error, warning and end or cut. Enable, disable, change title, add Restream destination and prepare YouTube.
- *Sounds* page with each sound, its family and English names translated.
- Own theme without a sound for a new event uses the one from its family or the default.
- End of volume matching: sound and number of songs.
- When describing a source: whether it is visible and how to fit it to the video.
- YouTube and TikTok at the same time: *Announce status* and `F2` with viewers from both.

### Changes

- Sounds by families: what works well sounds the same in the application and errors, warnings, running, enabling, disabling, disconnection or reconnection.
- *Scene* tab: position with words from the size and position box, without "near", and first hidden, covered or outside the video.

### Fixes

- *OBS panel*: no longer says that a source fitted with a layout is outside when it fits completely.
- No freeze with `Tab` waiting for OBS. It can always be closed.
- Editing an inactive profile does not change the OBS profile or leave it loading.
- Changing profiles from Guyrapu does not leave OBS waiting for a restart because of a different audio rate.
- YouTube or TikTok chat interrupted: disconnection and reconnection sound on returning.
- Error retried by the application: no longer sounds like an error.
- AI models updated: notice if the model does not respond or is paid.

## 3.0.0 beta 4, November 2026

Notices before broadcasting and opening OBS.

### New

- Before broadcasting to TikTok with an OBS profile without a key, Guyrapu warns and says where to write it in *Settings*, *Stream*.

### Fixes

- *Show OBS* no longer leaves Guyrapu hanging if OBS does not respond: it warns and offers to wait or *Close OBS*.
- Error and notice boxes show the buttons in the application's language.

## 3.0.0 beta 3, November 2026

Vertical OBS, profiles and computer tests.

### New

#### Broadcasting

- Restream profile with *Horizontal and vertical at the same time* orientation: Vertical Canvas sends horizontal to YouTube and vertical to the rest.
- Prepares the plugin, reopens OBS if needed and copies vertical scenes to the canvas. It follows the chosen scene.
- Vertical interrupted: notice, horizontal continues, retry every 30 seconds and notice on returning.

#### Profiles

- *Profiles* tab: list, change, create, duplicate and delete.
- *Edit settings…*: video, broadcast, recording, audio and monitoring.
- *Use for…*: horizontal, vertical or recording, also in *Preferences, OBS*. It changes when broadcasting or recording and comes back.
- *Prepare profiles…*: three, settings check and assignment without touching existing ones.
- List: `Delete`, `Enter` and the Applications key. New profile opens settings. Empty list indicates how to create one.

#### Tests

- *Test computer…*: records for seconds, warns about frame loss and offers lightweight settings. With Vertical Canvas it records the vertical canvas.
- Test recordings deleted at the end.
- *Test connection…*: private YouTube live stream that deletes itself, bit rate and offer to save it.
- At the end of a live stream: lost frames, cause and what to change in the profile.
- Tests and *Prepare profiles…*: wait sound and written error if they fail.

#### Scenes

- *Create vertical version*: copies the scene with a layout for the vertical live stream. At the end the previous one returns.
- *Apply layout…* to the vertical canvas: *Split in two* stacks sources and puts the chat in a strip at the bottom. *Automatic*: the camera takes its place.
- New distribution sized to the first source.

#### Chat

- Profile with YouTube and TikTok: *Chat that Guyrapu reads* reads both in one list, with platform per row.
- TikTok chat not lost if it starts earlier or takes time: waits three minutes and says the cause when it runs out.
- *Each platform's own sound* chooses when TikTok messages sound. *Announce which platform each message has when there are multiple chats* says it by voice.
- Each event: *Main voice without sound* or *Secondary voice without sound*.

#### Music

- Playlist editor: *Playlist songs* (play, delete, reorder). *All songs* with check boxes. No repeat.
- *Recordings and clips*: *Open folder* and, if OBS converts to MP4, the list opens the MP4.

#### Other

- *Close OBS* in *OBS* and *General* of the panel: close without forcing, without safe mode and notice if broadcasting or recording.
- Keys and sessions encrypted with Windows: copying the application to another computer asks to sign in again.
- Gemini accepts "AQ." keys. The main window appears earlier.
- Sources and audio lists with what is missing. Destinations, profiles and Restream events sound at the edges and search while typing.
- Restream profile list: one button per action.
- *Preferences* faster: each category is prepared once.
- TikTok with Restream to other active destinations: confirmation with its own sound, focus on *Cancel* and suggested profile.

### Fixes

- `Enter` works in *Recent items*, *Recordings and clips*, history, AI, profiles and Restream events and scenes.
- Check boxes with their own name and state. Restream profile list names YouTube even if there are other destinations.
- Panel open during OBS startup loads when it opens. Failed action reactivates buttons.
- OBS is no longer closed when changing profiles nor *Preferences* freezes when testing a voice. AI key with another format warns and allows using it.
- *Sources* no longer says that a new capture or a source off the air shows no image.
- *Test connection…* retries after an OBS error and says if the YouTube session expired.
- No longer says OBS is not responding if it is closed.
- Real duration at the end even if OBS reports zero. OBS closed badly opens without asking for safe mode.

## 3.0.0 beta 2, November 2026

First Guyrapu version: OBS, broadcasting, downloads and chat.

### New

#### OBS

- *General*: broadcast, recording, scene and microphone. `F1` opens the manual.
- *Scene*: sources with position, space and visibility. *Add source…* captures window, camera, image or chat.
- *Audio*: sources and filters with *Mute*, *Test level*, *Filters…* and *Listen*.
- *Apply layout…* distributes the scene. `Ctrl+F3` framing, `Ctrl+Shift+F3` face notices, `Alt+F3` hides camera.
- Two presses of `Ctrl+F3` guide with beeps.

#### Restream

- *Broadcast to* with *TikTok*, *YouTube* and Restream profiles. The profile activates channels, title and key.
- Profile with *YouTube, the channel of your Google session* creates the live stream and Restream forwards it.
- *Chat that Guyrapu reads* chooses YouTube or TikTok.
- Restream (`Ctrl+Shift+R`) with *Account*, *Destinations*, *Profiles* and *Events*. *Events* with upcoming, live and history.
- Restream with no OBS signal, recovered, weak or destination disconnected: its own notice.

#### Recordings

- *Recording* without broadcasting. *Recordings and clips* with clips and a menu to open file or folder, copy path or delete.
- *Record while broadcasting* records in the live stream. *Save clip* (`Alt+Shift+R`) saves 30 or 60 seconds.
- With *Allow clips requested from chat*, anyone saves a clip with `!clip`.

#### Chat

- TikTok: joins in one row and likes per person in another with amount.
- Polls on opening and closing, goals on completing and battles on starting and ending. `F2` says how they are going.
- Each event chooses a mode in *Live events*. The chat on video omits notices.

#### Downloads

- *Music* with *Collections*, *Search*, *Songs* and queue. *Match song volume* leaves them even.
- *Download manager*: *Search on YouTube* and *Downloads*. `Enter` downloads and `Space` puts it in music.
- Results with title, channel, duration, views and date. *Choose format…* with resolutions.
- *Preferences, Downloads*: folder, file names and yt-dlp channel.

### Changes

- "YTChat TTS" becomes Guyrapu and the application is `Guyrapu.exe`.
- 2.5.1 does not offer this beta: ZIP in a new folder and a copy of the previous `data`.
- Shortcuts to `Guyrapu.exe` with their key. Chat source to *Chat on video*.
- Language in *Preferences, General*, on restart.
- Without connection, *Recent items* (`Alt+S`) with the last ten live streams and videos.
- *Update channel*: *Stable* or *Beta*, with intermediate release notes.
- *Also show important notices in a message box* with result.
- `F2` with daily quota and, twice in a row, *Session status*.

### Fixes

- YouTube videos wait to be available before opening, without "End of the video".
- TikTok limiting requests: notice and half a minute wait, without taking it for an absent live stream.
- TikTok chat is not emptied on reconnecting.
- In *Downloads*, a waiting one is read as "queued" and uses format and folder when added.
- Interrupted live stream reconnects without interrupting the player, up to three times in ten minutes.
- `F2` with singular: "1 gift" and "1 Super Chat".

## 2.5.1, October 2026

Music and TikTok fixes, and new filters for songs.

### New

- The song list is filtered and sorted by title, artist, duration or recent, and the search box filters by the beginning of each word in any order.
- Typing several letters in a row takes to the element that starts that way in the history, AI, scheduled messages and music.

### Changes

- In custom lists, `Enter` checks and unchecks songs, *New playlist* and *Edit playlist* show the ones in the folder and warn which is missing.
- The application moves to the GPL-3.0 license. Versions up to 2.5.0 remain MIT.

### Fixes

- Music and player have separate volumes, matching raises quiet songs and crossfade does not leave the previous one sounding.
- If a TikTok live stream cannot be opened, the application warns with an error sound.

## 2.5.0, October 2026

Ask the AI what is seen in the broadcast and adds transitions between songs.

### New

- `Ctrl+Shift+I` opens a window to ask the AI what is seen in the broadcast or an OBS source, and `Ctrl+Shift+F2` does the quick query.
- *Preferences*, *Artificial intelligence* chooses provider and model and saves the key in Credential Manager, and the first send asks for confirmation. A black screenshot is not sent.
- The crossfade between songs skips silence, lasts 6 seconds and is adjusted from 0 to 12.
- `Ctrl+Shift` and a number read the ten most recent messages with a screen reader or the chosen voice.
- The microphone says what device it uses with `Alt+Shift+M` and warns if it receives no sound.
- *Preferences*, *Sounds* allows silencing each sound and a tone warns if another application uses a global shortcut.

### Changes

- Matching corrects the difference between songs and is measured with a button.

### Fixes

- The panel returns to OBS after restarting the application and the *Broadcast* window explains what the live stream captures, without sound.
- On TikTok the user name allows uppercase, the chat waits for the live stream and the live stream is not paused.
- `F2` separates current and total viewers on TikTok.

## 2.4.1, October 2026

Automatic update fix.

### Fixes

- The automatic update quickly detects the closing of the previous version and continues without waiting or showing the error.

## 2.4.0, October 2026

Music while broadcasting, without another application.

### New

- Music shortcuts use `Ctrl+Alt`: `Space` plays and pauses, `Arrows` change song or volume, `T` says what is playing, `M` mutes, `D` stops, `A` toggles shuffle and `R` repeats.
- `Ctrl+Alt+Shift+Arrows` moves forward and back 10 seconds.
- When capturing a shortcut it warns if `AltGr` types a character and music shortcuts can work in any application.
- Music uses the Windows Music folder, with order, repeat, volume and output in *Preferences, Music*, and announces title, artist or nothing.
- `Ctrl+Shift+M` opens *Music* to search without accents, play or queue results and go to one with `Enter`. It supports custom lists, .m3u8, YouTube links and reordering with `Alt+Arrows`.
- Matching measures each song and corrects the volume when starting it, with progress in *Music* and `F2`. On opening and pressing *Play*, it follows the last queue.

### Changes

- Connect and disconnect become `Alt+Shift+C` and `Alt+Shift+D`, the message list to `Alt+Shift+L` and the OBS microphone to `Alt+Shift+M`.
- Marking an issue becomes `Alt+Shift+I`, copying the link to `Alt+Shift+E` and the *Download manager* to `Ctrl+Shift+D`. Keys are named in English and custom shortcuts are kept.

### Fixes

- A connection loss does not close the live stream: it warns, retries at 1, 2, 5 and 10 seconds and, on returning, says "Chat reconnected" without repeating read messages.
- The *YouTube live stream* window fits on low screens, read-only fields are reached with `Tab` and *Preferences* shows whole names.

## 2.3.4, October 2026

Broadcast and chat fixes with an unstable network.

### Fixes

- A notice says when OBS cannot keep up and is disabled with `Ctrl+Shift+A`. Network and reconnection notices always continue.
- `Ctrl+Shift+E` copies the link of a private or made-for-kids live stream created by the application.
- The chat stops retrying a finished live stream and warns once "The live stream ended. Chat disconnected." If it is still live, it exhausts the twenty attempts.

## 2.3.3, October 2026

Fix for the stop live stream button while OBS confirms.

### Fixes

- While *Stop* waits for OBS confirmation, the button says *Stopping the live stream*. Pressing it warns that OBS is being waited for and does not start another broadcast in either window.

## 2.3.2, October 2026

Fixes for broadcasting with an unstable network and an option for the player to use fewer resources.

### New

- The *Play sound only, without the picture* check box in *Preferences*, *Player* avoids decoding picture on YouTube and TikTok and frees the video card for OBS.

### Fixes

- The *Stop* button says "Broadcast stopped" when OBS confirms. If it takes more than three seconds it warns that it is waiting and after ninety it suggests stopping in OBS.
- If YouTube does not confirm the end of the live stream, it retries every fifteen seconds for ten minutes and warns on succeeding or tries again on opening.
- The application warns when OBS loses and recovers the connection.
- It warns when the computer cannot keep up with the frame percentage and suggests closing applications.
- Each type of notice repeats at most once per minute.

## 2.3.1, October 2026

Updater fixes and a new *General* page in *Preferences*.

### New

- *Preferences*, *General* is the first page and brings together updates at startup, ask on exit, remember the last link, startup sound and data folder.
- *General* allows exporting and importing preferences without account keys.
- *General* allows resetting them to factory defaults and keeps a previous copy.

### Fixes

- The second update no longer fails. To go from 2.3.0 to 2.3.1 the `data\actualizacion\nueva` folder has to be deleted, and not for the following ones.
- The update window is seen whole, grows with its content, puts the buttons in a row and can be enlarged.

## 2.3.0, October 2026

More voices to read the chat and more options when creating a YouTube live stream from the application.

### New

- *Preferences*, *Voices* chooses engine, voice, speed, volume and tone, with *Test voice* and immediate application on saving. There are Windows, OneCore and ElevenLabs voices.
- If ElevenLabs fails, the Windows voice reads the message and warns once. It supports a limit per session and *Check key* reports voices and characters used.
- If there is a new version, at startup its window opens with release notes and *Download and install* and *Later* buttons.
- The *YouTube live stream* window remembers latency, made-for-kids option, rewind, category, tags, thumbnail and playlist.

### Changes

- The voice is saved by name and speed goes from 0 to 100 with `F9` and `F10`.
- Saving preferences is instant, sounds when pressing *Save* and then says "Preferences saved."
- When an update ends, the result opens when there is no live stream or open window and each notice has its own sound.

### Fixes

- If YouTube rejects the thumbnail, category, tags or playlist, the live stream broadcasts anyway and the application says why.

## 2.2.1, October 2026

Fixes to update without problems and a lighter installation package.

### Changes

- The installation package is lighter and stops including Google documents and an unused library.

### Fixes

- OBS does not block updates: it uses its own files and the file in use notice indicates closing OBS before retrying.
- To go from 2.2.0 to this version OBS has to be closed if it was opened from 2.2.0.

## 2.2.0, October 2026

Start and end a YouTube or TikTok live stream from the application, without OBS or Restream, own update, Google sign-in without credentials and new sounds depending on who writes.

### New

- The *Broadcast live* button chooses YouTube or TikTok, opens OBS without moving focus, reads a review and switches to *End live stream*.
- YouTube asks for title, description and privacy in a window, creates the live stream and connects the chat. TikTok broadcasts with the OBS TikTok profile.
- The *Broadcast* window, with `Ctrl+Shift+T`, chooses the captured window and shows what `Ctrl+F2` describes. `F2` says the status and how far behind it is, with `Ctrl+End` to return.
- If another source covers the panel, it goes in front and says which one was covering it, and `Ctrl+Shift+E` copies the live stream link.
- All sounds are new recordings, different depending on who writes. On TikTok they sound as someone joins, follows, shares or sends a chest, gifts by size and hearts every three seconds.
- `F3` says the author of the last read message.

### Changes

- Signing in with Google does not require own credentials: pressing *Sign in* in *Preferences*, *API and session* and passing the unverified application notice is enough.
- The application updates itself from *Help*, *Check for updates* and returns to the previous one if the new one does not open, keeping data. Updating yt-dlp has a window with progress.

### Fixes

- An internet cut does not end the YouTube live stream: OBS reconnects and warns, and on ending it, it closes on YouTube.
- The application does not close on its own when ending a live stream and scheduled messages only go to its own live stream.

## 2.1.0, October 2026

Includes chat panel, writing in the chat, OBS scene composition without seeing the screen, better player, orderly downloads and data in its own folder.

### New

- In *Broadcast* the scene is composed by moving, resizing, hiding or locking sources and hearing what covers it, and the chat panel goes to the live stream on a transparent page.
- From *Broadcast* the live stream is broadcast and recorded and the scene goes on air, and `Ctrl+Shift+M` mutes the microphone.
- Writing in the chat and in comments is done with its box, *Send* button and own window, and `Enter` copies the message and `Alt+Enter` opens writing.
- Videos and live streams with separate tracks are played and allow moving forward and back, and `Ctrl+End` returns to the live stream.
- Reading can say the message first and then the author, and difficult names allow aliases.
- The download history has its own tab and the end warns with the window open or closed.

### Changes

- In *Preferences*, shortcuts are captured with a reset button and `Ctrl+Shift+P`, `Ctrl+Shift+H` and `Ctrl+Shift+I` are added.
- Configuration, credentials, history, aliases and scheduled messages move to the data folder.

### Fixes

- The player responds instantly and does not freeze on live streams.
- The slider and `F2` say how far behind the live stream it is and going back does not go back two hours.
- `F2` says viewers and duration of the live stream.
- TikTok reconnects and a cut no longer exhausts reconnection attempts, and on reconnecting to another live stream nothing from the previous chat or video arrives.
- Connecting is fast and disconnecting during "Connecting" works.
- Downloads run two at a time with a queue in order and cancel closes the applications that download.

## 2.0.1, August 2026

Version of fixes and small improvements: existing features get in the way less and give better notices.

### New

- yt-dlp is updated from *Tools*, *Update yt-dlp*, checking the file, and downloads use that same copy.

### Fixes

- The player controls and shortcuts always work and, without video, they say if none is loaded or the player is not available. On playing it warns "Loading video".
- If the network does not respond, the video is not available or too many requests were made, the application says so.
- In *Preferences*, shortcuts are grouped and the reader announces which group each button belongs to.
- Notices are also read on a braille display and a menu entry that led nowhere was removed.
- Reconnecting to another live stream without disconnecting no longer leaves the chat reading twice.

## 2.0.0, July 2026

Reliable TikTok live streams, live stream history, search by letters, second voice for events, configurable `F2` and better player.

### New

- TikTok live streams read comments with their author, play the video and show viewers in `F2`.
- The *Live stream history*, in *File*, saves what has been seen in YouTube and TikTok tabs and allows returning with `Enter` to a live stream without remembering the link.
- Typing letters in a row in the chat or comments takes to the message that starts that way, wraps around the list and warns if there are no matches.
- Events can be read with a second voice and `F2` is configured to choose what live stream data it announces.
- In *Preferences*, *Shortcuts* are captured by pressing a button and keys and the application checks that the combination is valid.

### Fixes

- The chat is smoother with the reader and YouTube reconnects on its own.

## 1.0.0, July 2026

First version: reads the YouTube Live chat and comments, replies and posts, plays video, moderates, sends to the chat with the official API and reads TikTok live streams with keyboard, voice and braille.
