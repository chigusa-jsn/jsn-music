# jsn-Music

フィールドの音楽MOD（NeoForge 1.21.1）。サーバーとクライアントの両方に入れてください。

- バニラの曲を止めて、**バイオームごとのオリジナル曲**を流します。
  - バイオームの割り当ては `assets/jsn_music/music.json` に書いてあります。
- 運営がコマンドで決めた**エリア**では、そのエリアの曲を流します。
- `/music force` で、特定のプレイヤーに曲を強制で流せます（イベントやダンジョン用）。

曲の優先順位は、強い順に「force → エリア（重なったら小さいほう） → バイオーム → default」です。
バイオームの曲は、境目で切り替わりすぎないように、5秒そこにいたら切り替わります。

## コマンド（OPのみ）

| コマンド | 内容 |
|---|---|
| `/music area add 名前 半径 曲` | 今いる場所を中心に、±半径の箱をエリアにする |
| `/music area box 名前 x1 y1 z1 x2 y2 z2 曲` | 2つの角を指定してエリアにする |
| `/music area track 名前 曲` | エリアの曲を変える |
| `/music area remove 名前` | エリアを消す |
| `/music area list` | エリアの一覧 |
| `/music force プレイヤー 曲` | 強制で流す（`clear` で解除） |

曲は `jsn_music:xxx` の `xxx` だけ書けばOKです（例: `field.forest`）。
ほかのMODやリソースパックの曲は、`modid:xxx` のように書きます。

## 曲を追加・差し替える

1. `.ogg` ファイル（Vorbis）を `assets/jsn_music/sounds/` に置きます。
   - BGMなので、ステレオで大丈夫です。
2. `assets/jsn_music/sounds.json` に曲のIDを書きます。
   ```json
   "area.plaza": { "sounds": [ { "name": "jsn_music:area/plaza", "stream": true } ] }
   ```
   この例では、ファイルは `sounds/area/plaza.ogg` になります。
3. `/music area add 広場 40 area.plaza` で使えます。

MODを作り直さなくても、**サーバーのリソースパック**に同じ形（`assets/jsn_music/...`）で入れれば差し替えられます。

## 曲づくり

`tools/music/` に、曲を作るスクリプトがあります（numpy と ffmpeg を使います）。

```
python3 tools/music/meadow.py out.ogg
```
