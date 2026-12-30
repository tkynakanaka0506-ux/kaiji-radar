# 画像の作り方の準備

```bash
python3.13 -m venv v && v/bin/pip install bpy==5.3.1 pillow numpy
mkdir -p design/out
```

# 開示レーダーの計器

`radar/core.webp`（金属とガラスの本体）と `radar/core-lights.webp`（灯りが金属に回った分だけの型。
色は `radar/index.html` の CSS で付ける）の作り方。上と同じ準備をしてから使う。

```bash
mkdir -p design/out
v/bin/python design/radar_core.py design/out 960 90
v/bin/python design/radar_core_web.py design/out radar
```

寸法の1は、画面の円（SVGの±200）の100にあたる。輪は1.72、点は0.78〜1.33の位置に重なるので、
形を変えたら `radar/index.html` の `ring(172,…)` と点の半径も合わせる。

# 開示レーダーのオーラ

`radar/core-aura.webp` は、計器の裏の照明が壁に反射し、もやに散る光。画像の幅は計器の直径の2.75倍（`radar/index.html` の `.aura`）。

```bash
v/bin/python design/radar_aura.py design/out 1100 72    # 約7分
v/bin/python design/radar_aura_web.py design/out radar
```
