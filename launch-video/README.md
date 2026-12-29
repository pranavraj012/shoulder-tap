# The demo video

Needs Node, ffmpeg and the voices (`tap setup`). In this folder:

```
npm install
uv run python sound.py      # voices, music and timings
npm run render              # the pictures, into out/
```

`src/Launch.tsx` draws it. `sound.py` decides what is said and when.
