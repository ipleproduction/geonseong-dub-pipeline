# geonseong-dub-pipeline

성우 동아리 건성에서 애니메이션 한 장면을 한국어로 더빙할 때 쓰는 도구 모음이다. 원본 영상에서 대사를 지우는 일부터 대본의 시각 맞추기, 배우용 연습 페이지, Audacity 녹음 추출, 사후편집, AI 검토까지 이어진다.

영상, 음원, 대본, 녹음은 들어 있지 않다. 저작권이 있는 작품과 참여자의 목소리는 이 저장소에 올리지 않는다.

## 흐름

| 단계 | 폴더 | 하는 일 |
|---|---|---|
| 1. 대사 제거 | `separate/` | 음악과 효과음만 남긴 배경을 만들고, 모델별 결과를 비교한다 |
| 2. 대본과 시각 | `script/` | 받아쓰기, 음소 단위 정렬로 줄마다 정확한 시작과 끝을 구한다 |
| 3. 연습 페이지 | `web/` | 배우가 보면서 연습하는 웹페이지와 대본 DOCX·PDF를 만든다 |
| 4. 녹음 추출 | `takes/` | Audacity 프로젝트에서 클립과 잘려 숨은 부분까지 꺼내고 받아쓴다 |
| 5. 사후편집 | `mix/` | 화면에 맞춰 배치하고, 음량을 맞춰 섞고, 자동으로 검사한다 |
| 6. 검토 | `review/` | 서로 다른 관점 10개로 AI 검토를 반복한다 |

작업 중에 겪은 문제와 정한 원칙은 [docs/lessons.md](docs/lessons.md)에, 단계별 명령은 [docs/workflow.md](docs/workflow.md)에 있다.

## 예제로 돌려 보기

원본 영상이나 GPU 없이 3, 5단계를 시험할 수 있다. 예제의 영상과 소리는 합성한 것이고 대본은 지어낸 것이다.

```bash
pip install -r requirements.txt
playwright install chromium
python example/make_example.py projects/example
bash mix/render.sh projects/example
bash web/make_videos.sh projects/example
python web/build_page.py projects/example
```

결과는 `projects/example/out/dub.mp4`와 `projects/example/web/index.html`이다. Windows에서는 Git Bash에서 `PYTHON=python`을 붙이고, `PYTHONUTF8=1`을 설정한다.

## 필요한 것

- Python 3.11 이상, ffmpeg
- GPU 단계(1, 2, 4단계의 받아쓰기): NVIDIA GPU. RTX 3080 10GB에서 사용했다
- PDF와 페이지 검사: Playwright. `web/check_page.py`는 설치된 Chrome을 쓴다
- 6단계: `codex` CLI

## 프로젝트 폴더

```
project.json     제목, 길이, 장면, 배우와 배역
lines.json       줄 번호, 시작(t), 끝(e), 화자(spk), 한국어(ko), 원문(src)
placement.py     녹음의 어느 부분을 화면 몇 초에 놓을지, 배역별 음색 설정
audio/           original.wav, background.wav (48kHz 스테레오, 같은 길이)
video/           original.mp4
takes/           녹음 클립
```

형식은 `example/make_example.py`가 만드는 폴더를 보면 된다.

## 외부 모델

- [audio-separator](https://github.com/nomadkaraoke/python-audio-separator)와 BS-Roformer, MelBand Roformer 가중치
- [Bandit v2](https://github.com/kwatcharasupat/bandit-v2) (코드 Apache-2.0, [가중치](https://zenodo.org/records/12701995) CC BY-SA 4.0)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) large-v3, torchaudio MMS_FA

모델과 가중치는 포함하지 않으며 각자의 라이선스를 따른다.
