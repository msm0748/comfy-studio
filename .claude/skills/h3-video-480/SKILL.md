---
name: h3-video-480
description: 에이전트가 직접 영상을 생성할 때의 기본 방식. "영상 만들어줘/뽑아줘", 같은 인물로 여러 장면, 스토리 영상, 일본어·한국어 대사 영상 등 MiniMax H3 Singularity V2로 영상을 만들 때 반드시 사용. 480p(864×480)로만 생성하고, 사용자가 업스케일을 요청할 때만 Real-ESRGAN으로 720p 업스케일한다.
---

# H3 영상: 480p 생성, 업스케일은 요청 시 ESRGAN

사용자가 정한 방식이다 (2026-12-14). 같은 장면을 2단계 720p, H3 AI 업스케일, Lanczos, ESRGAN으로 비교한 뒤 **480p 생성 + ESRGAN 업스케일** 결과를 가장 좋다고 골랐다.

먼저 `commercial-models` 스킬을 확인한다. 이 스킬은 에이전트가 직접 영상을 만들 때의 규칙이며, comfy-studio 앱의 영상 생성 방식(`comfy-studio/lib/video/workflow.ts`)은 바꾸지 않는다.

## 규칙

1. 영상 생성 요청이면 **480p로만** 만든다: Singularity V2, 864×480 (세로는 480×864), 9단계 한 번 생성, 24fps, 오디오 포함.
2. 생성 후 **업스케일을 자동으로 하지 않는다.** 결과를 보여주고 끝낸다. 필요하면 "업스케일이 필요하면 말해 달라"고 한 줄로 알린다.
3. 사용자가 업스케일을 요청하면 **Real-ESRGAN**(`RealESRGAN_x2plus.pth`)으로 한다: 2배 확대 후 Lanczos로 1280×720(세로 720×1280). 오디오는 원본 그대로. H3 잠재공간 업스케일이나 2단계 720p 재생성으로 바꾸지 않는다.
4. 사용자가 해상도·방식을 따로 지정하면 그 지시를 따른다.

## 생성: `scripts/gen480.py`

```powershell
C:\ComfyUI\ComfyUI_windows_portable\python_embeded\python.exe -I C:\ComfyUI\.claude\skills\h3-video-480\scripts\gen480.py <spec.json>
```

spec.json 형식은 스크립트 맨 위 주석에 있다. 요점:

| 항목 | 값 |
|---|---|
| `mode` | `ref`: 인물 사진을 레퍼런스로, 장면은 매번 새로 (여러 장면에서 같은 인물). 프롬프트에서 인물은 `<Picture 1>`로 부른다. `i2v`: 사진이 첫 프레임 (배경까지 같음). `t2v`: 텍스트만 |
| `aspect` | `landscape` 864×480, `portrait` 480×864 |
| `seconds` | 5~10 (5초 = 124프레임) |
| `clips` | 프롬프트 목록. 클립마다 순서대로 생성 |

- 여러 장면에 같은 인물이 필요하면 먼저 Z-Image Turbo로 인물 레퍼런스(전신, 단색 배경, 의상이 잘 보이게)를 만들고 `ref` 모드로 쓴다. 의상·머리 모양을 프롬프트에도 같이 적으면 유지가 잘 된다.
- 대사는 프롬프트에 `says in Japanese: "..."`처럼 원문을 넣는다. 5초에 한두 문장이 적당하다.
- 결과: `ComfyUI\output\<name>\clipN_480p_00001_.mp4`. 중간에 멈춰도 다시 실행하면 끝난 클립은 건너뛴다(`state.json`).
- 실측 (RTX 3090, 5초): 클립당 약 86~102초 (모델이 이미 올라와 있으면 86초).
- 오래 걸리므로 백그라운드로 실행하고, 끝나면 프레임을 뽑아 인물 유지와 화면을 확인한 뒤 보여준다. 소리는 직접 들을 수 없으므로 대사가 맞는지는 사용자에게 확인을 부탁한다.

## 업스케일 (요청 시에만): `scripts/upscale_esrgan.py`

```powershell
C:\ComfyUI\ComfyUI_windows_portable\python_embeded\python.exe -I C:\ComfyUI\.claude\skills\h3-video-480\scripts\upscale_esrgan.py <video.mp4> [<video2.mp4> ...]
```

- 결과: 원본과 같은 폴더에 `<원본이름>_esrgan720_00001_.mp4` (예: `clip1_480p_00001_.mp4` → `clip1_480p_esrgan720_00001_.mp4`).
- 실측 (5초 클립): 약 62초.
- 모델 파일: `ComfyUI\models\upscale_models\RealESRGAN_x2plus.pth` (공식 GitHub 릴리스 v0.2.1, 67MB). 없으면 사용자에게 받아도 되는지 묻고 설치한다.
- 라이선스: 코드는 BSD-3-Clause, 가중치는 별도 표기 없음. 사용자가 이를 알고 상업 사용을 승인해 `commercial-models`의 허용 목록에 있다 (2026-12-14). 따로 경고하지 않는다.

## 문제가 생기면

- aimdo `VRAM Allocation failed` / "aimdo memory compile error"가 나면 같은 프로세스에서 재시도하거나 `/free`를 부르지 말고 ComfyUI를 재시작한다. ComfyUI는 예약 작업(S4U)으로 실행되어 프로세스 종료에 관리자 권한이 필요하다 (`autostart/README.md`).
- 업스케일 결과를 고를 때 참고한 비교 자료: `ComfyUI\output\claude_compare480\`.
