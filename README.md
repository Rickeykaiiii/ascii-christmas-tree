# ASCII 크리스마스 트리

회전하는 3D 크리스마스 트리를 문자로 그리는 Python 애니메이션입니다.
초록색 ASCII 솔잎으로 된 3D 트리가 회전하고, 금색 나선 장식과 빨강·금색 장식,
깜빡이는 전구 170개, 리본 달린 선물, 꼭대기 별, 크리스마스 문구가 차례로 등장합니다.
꼭대기 오각별은 항상 정면을 향해 다섯 꼭짓점이 또렷하게 보입니다.
별 전체가 밝아졌다 잦아들며, 표면을 지나는 빛과 꼭짓점 주변의 섬광이 반짝입니다.
배경에는 눈이 내리고, 흰색·금색·푸른색 별빛이 서로 다른 주기로 반짝입니다.
원본 영상의 전체 소스 코드를 복원한 것은 아닙니다.

![ASCII 크리스마스 트리 미리보기](docs/preview.png)

## 실행 (macOS)

Python 3.10 이상이 필요합니다. 저장소를 내려받은 뒤 터미널에서
프로젝트 폴더로 이동해 아래 명령을 실행하세요.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python christmas_tree.py
```

이미 `.venv`에 패키지를 설치했다면 다음부터는 바로 실행할 수 있습니다.

```sh
.venv/bin/python christmas_tree.py
```

- `Space`: 일시정지 / 계속
- `R`: 등장 애니메이션 다시 시작
- `S`: 이 폴더에 현재 화면 PNG 저장
- `Esc`: 종료

완성된 트리를 바로 보려면:

```sh
.venv/bin/python christmas_tree.py --no-intro
```

창을 열지 않고 원하는 시점의 이미지를 저장하려면:

```sh
.venv/bin/python christmas_tree.py --screenshot preview.png --time 17
```

`--seed 123`처럼 다른 정수를 지정하면 가지와 눈의 배치가 달라집니다.

## 영상 저장

FFmpeg가 필요합니다. macOS에서 Homebrew를 사용한다면 다음 명령으로 설치하세요.

```sh
brew install ffmpeg
```

등장 애니메이션부터 20초짜리 무음 MP4로 저장:

```sh
.venv/bin/python christmas_tree.py --video christmas_tree.mp4 --duration 20
```

완성된 트리부터 10초 저장:

```sh
.venv/bin/python christmas_tree.py --video christmas_tree_complete.mp4 --duration 10 --no-intro
```

기본 30fps이며 `--fps 60`으로 바꿀 수 있습니다. 저장 중에는 창이 열리지 않습니다.
이미 같은 이름의 파일이 있으면 다른 이름을 지정하세요.

가상환경, 원본 캡처, 생성한 영상은 `.gitignore`에 따라 Git에 포함되지 않습니다.
