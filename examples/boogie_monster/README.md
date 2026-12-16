# The Boogie Monster (a 2-minute dance video)

"In this town, if you stop dancing, you turn into a disco ball." Leo, the worst dancer in town, beats the giant
Boogie Monster (who copies every move he sees) by dancing terribly. Script: `scripts/boogie_monster.md`.

Everything in it is new: the **town_square** set (the monster's glowing hole, a DJ booth, shops, a clock at noon),
the **Boogie Monster** (`tools/make_monster.py`), ten **painted characters** (`tools/paint_cast.py`: Leo, Nova,
Blaze, Leo's dad and grandma, the mailman, Principal Plum, DJ Ray, Chef Rosie, Kim), the **disco-ball** props and
the **three.js dances**.

## How it's made

| step | what | command |
|---|---|---|
| staging | 52 beats written by a small program (it tracks where every disco ball rolls) | `python examples/boogie_monster/make_plan.py` |
| voice | free offline Kokoro voice, with silent gaps for the dance breaks (`pause_after`) | `python make_video.py voice boogie_monster --target 120` |
| music | the beat grid + an original stand-in hip-hop beat (speeds up, tape-stops, drops back in) | `python make_video.py music boogie_monster` |
| dances | three.js plans every move on the beat (`bounce/threejs`), the engine adds its bounce | (automatic, verb `dance`) |
| check | 0 problems | `python make_video.py check boogie_monster` |
| quick look | the whole animation in a browser, at once | `python bounce/threejs/make_preview.py bounce/clips/boogie_monster` |
| video | Blender | `python make_video.py preview boogie_monster` or `final` (full HD, needs a good computer) |

## Using the real song ("Dead Fresh" or any song you own)

The video is timed to a beat grid, not to one song. To put your own copy of a song on it:

1. Save it as `bounce/clips/boogie_monster/audio/song.mp3`.
2. Run `python bounce/tools/song_swap.py bounce/clips/boogie_monster`
   (it finds the song's tempo and beats and stretches it onto the video's beats; `--start 42` picks where in the
   song the music begins).
3. Run `python make_video.py post boogie_monster` (a few seconds: only the sound is redone, the dances stay on the
   beat).

Or ask Claude: "use my song for the boogie monster video".

Posting it? Platforms may mute or claim videos with commercial songs. Adding the song in the YouTube Shorts or
TikTok editor uses their licensed music instead.
