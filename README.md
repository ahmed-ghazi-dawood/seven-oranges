# Seven Oranges

A website for a juice brand that doesn't exist. The page opens like a bottle: the cap turns and jumps off, the juice leaps out in slow motion, floods the screen and becomes the page.

**[Open it](https://ahmed-ghazi-dawood.github.io/seven-oranges/)** or [watch its launch film](https://ahmed-ghazi-dawood.github.io/seven-oranges/media/film.mp4)

[![The bottle opens, the juice floods the screen and the website appears](docs/open.gif)](https://ahmed-ghazi-dawood.github.io/seven-oranges/)

I invented the brand to have something fresh to film. Its launch film starts with the bottle in 3D, follows the juice out of it, and goes on in a white studio, where the 3D things meet flat colour and type:

[![Oranges roll in and big words move through a white studio](docs/film.gif)](https://ahmed-ghazi-dawood.github.io/seven-oranges/media/film.mp4)

## How the juice works

- **It's a real fluid simulation.** Blender works out how the juice leaves the bottle, and a second one how it rises in front of the lens.
- **The slow motion is in the physics.** Everything happens eight times slower, so gravity has to be 64 times weaker. That way the drops stretch and fall the way they do in front of a high-speed camera.
- **The film turns into the page.** Its last picture is one flat orange, the exact orange of the page. From there the page's own juice takes over: a row of 97 springs, each pulling at its neighbours. Move the pointer over it and it makes waves.
- **The bottle, the oranges and the boxes are code too.** The glass is turned on a lathe from two outlines, thousands of drops of cold water sit on it, and the oranges get their pores from two layers of a cell pattern.

## How the page works

One HTML file, one stylesheet and one short script. No framework, nothing to build. If somebody has asked their system for less motion, the film doesn't play and the page is just there.

## Files

| File | What it is |
|---|---|
| [`index.html`](index.html), [`style.css`](style.css), [`app.js`](app.js) | The website |
| [`media/`](media) | Its pictures, its two short films and the launch film |
| [`bottle/`](bottle) | The Blender scripts behind the pictures and the two short films |

In [`bottle/`](bottle):

| File | What it does |
|---|---|
| [`make.py`](bottle/make.py) | Runs everything below in the right order |
| [`bottle.py`](bottle/bottle.py), [`room.py`](bottle/room.py) | The bottle, its cap and print, the drops, the oranges, the room and its light |
| [`sim.py`](bottle/sim.py), [`flood.py`](bottle/flood.py) | The two simulations: the leap out of the bottle and the wave |
| [`pack.py`](bottle/pack.py), [`fluid.py`](bottle/fluid.py) | Clean up every simulated frame and work out how fast each point moves, for true motion blur |
| [`shot.py`](bottle/shot.py), [`clean.py`](bottle/clean.py) | The opening film, one camera move, and a small retouch |
| [`stills.py`](bottle/stills.py) | The boxes, the three days and the rolling oranges |
| [`label.py`](bottle/label.py), [`carton.py`](bottle/carton.py), [`grade.py`](bottle/grade.py), [`media.py`](bottle/media.py) | The print, the colours, and the finished files |

To make it all yourself you need Blender 4.2, ffmpeg, Python with Pillow and numpy, an NVIDIA RTX card and some patience:

```
cd bottle
python make.py --quick     small and rough, to see if it works
python make.py             the way it is on the website
```

Fonts and sounds: [CREDITS.md](CREDITS.md). Made by [Ahmed Ghazi](https://www.behance.net/ahmedqi23ghazt) with AI assistance. MIT licence.
