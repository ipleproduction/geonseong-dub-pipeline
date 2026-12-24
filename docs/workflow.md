# 단계별 사용법

아래에서 `P`는 프로젝트 폴더다.

## 1. 대사 제거

```bash
git clone https://github.com/kwatcharasupat/bandit-v2                   # 처음 한 번
curl -L -o checkpoint-multi.ckpt https://zenodo.org/records/12701995/files/checkpoint-multi.ckpt
bash separate/vocal_remove.sh P/audio/original.wav P/audio/voc_bg.wav   # BS-Roformer. 2단계가 voc_bg_vocals.wav를 쓴다
bash separate/background.sh P                                           # 2단계 뒤에 실행. P/audio/background.wav
```

`background.sh`가 기본 방법이다. 대사 앞뒤 0.3초까지는 BS-Roformer, 나머지는 Bandit v2 결과를 쓴다. 이미 만든 중간 결과는 다시 쓰므로 줄의 시각을 고친 뒤 다시 실행해도 금방 끝난다. `bandit-v2`와 가중치가 다른 폴더에 있으면 `BANDIT_DIR`로 알려 준다. 대본에 없는 비명이나 숨소리도 더빙했다면 5단계에서 나온 `P/events.json`을 두 번째 인자로 넘긴다.

모델을 비교할 때는 `python separate/compare.py P/audio/original.wav P/lines.json <결과.wav> <결과.wav> <결과.wav>`를 쓴다.

`vocal_remove.sh`는 `~/venvs/sep`에 `audio-separator`가 설치된 Linux와 systemd를 전제로 한다. 다른 환경에서는 `audio-separator`를 직접 실행해도 된다.

`compare.py`의 "남은 목소리" 값은 여러 결과의 중앙값을 기준으로 하므로 셋 이상을 넣어야 의미가 있다.

## 2. 대본과 시각

```bash
python script/transcribe_words.py P/audio/original.wav words.json en
python script/force_align.py P/audio/voc_bg_vocals.wav P/lines.json
python script/make_srt.py P ko 한국어.srt
```

자막의 시각은 더빙에 쓰기에 느슨하다. `force_align.py`는 분리한 목소리에 원문을 음소 단위로 맞춘다. 139줄짜리 장면에서 135줄이 손으로 확인한 시각과 0.1초 안에서 일치했고, 비명이나 겹친 대사처럼 점수가 낮은 줄은 따로 출력했다. 그런 줄은 직접 듣고 `t`, `e`를 고친 뒤 `"fixed": true`를 붙인다.

## 3. 연습 페이지

```bash
bash web/make_videos.sh P
python web/build_page.py P
python web/check_page.py <주소>
```

- 배우를 고르면 자기 줄만 진하게 보이고, 줄을 누르면 그 장면으로 이동한다
- 원본 음성과 대사 제거를 전환한다
- 장면 끝에서 멈추므로 녹음을 끊거나 역할을 바꿀 위치가 분명하다
- 같은 배우의 두 배역이 가까이 붙은 줄에는 "따로 녹음"이 붙는다
- 창이 크면 글자와 배치가 함께 커지고 고화질 영상을 쓴다

`web/`의 `index.html`, 영상, 문서를 정적 호스팅에 올리면 된다. 저작물이 들어 있으므로 비밀번호 등으로 접근을 제한한다.

## 4. 녹음 추출

```bash
python takes/cut_takes.py 녹음.aup4 P
python takes/transcribe_takes.py P ko "작품 이름과 등장인물"
```

원본 파일은 복사해서 읽기만 한다. 트림으로 가려진 소리는 `takes/hidden/`에 따로 나온다.

## 5. 사후편집

받아쓰기 표를 보고 `placement.py`를 쓴다.

```python
P('rabbit','0_rabbit_00', (1.20,3.35,12.40,dict(r=1.05)), (4.10,4.62,15.0,n), fx='mono')
#  배역     클립           녹음 시작, 끝, 화면 시각, 옵션       비언어 소리     공간
```

| 옵션 | 뜻 |
|---|---|
| `r` | 빠르기. 0.85~1.13 안에서 쓴다 |
| `n` | 비명, 웃음, 숨 같은 비언어 소리. 원래 크기 차이를 더 남긴다 |
| `db`, `hs`, `eq` | 줄 단위 음량, 고음, ffmpeg 필터 |
| `post`, `dk` | 자동 음량 조절을 마친 뒤의 가감, 배경을 낮추는 한도(dB) |

파일 전체 설정: `PITCH`, `EQ`, `SPACE_FX`, `DEESS`, `NONVERBAL_LEVEL`, `RESTORE`(원본 소리 되살리기), `DUCK_CAP`, `TICKS`, `TAKE_FILTER`.

```bash
bash mix/render.sh P
```

`out/mix.wav`, `out/dub.mp4`, 배역별 `stems/`, 검사 결과 `sync.txt`, `levels.txt`, `timing.md`, 4fps 화면 시트 `sheets/`가 나온다. 울림이 의심되면 `mix/check_reverb.py P`를 실행한다.

## 6. 검토

```bash
bash review/loop.sh P 1     # 지적을 확인해 고치고, 결정을 P/review/decisions.md에 적은 뒤 2, 3, ...
```

한 번에 관점 3개가 동시에 돌고, 10번이면 관점마다 3번씩 본다. 매번 `render.sh`를 다시 실행하고 `levels.txt`를 확인한다. 이전 버전으로 돌아갈 수 있도록 영상과 `placement.py`를 버전마다 남긴다.
