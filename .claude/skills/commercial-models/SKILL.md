---
name: commercial-models
description: ComfyUI 작업(이미지·영상·오디오 생성, 워크플로 구성, 모델 선택·다운로드)을 하는 모든 에이전트 작업에서 반드시 먼저 참고. 상업적 사용이 가능한 모델만 사용하도록 허용/금지 모델 목록과 규칙을 제공.
---

# 상업적 사용 가능 모델만 사용

이 프로젝트의 결과물은 상업용(광고 콘텐츠 등)이다. **ComfyUI 에이전트 작업을 할 때마다 이 목록을 먼저 확인하고, 상업적 사용이 가능한 모델만 사용한다.**

## 허용 (상업적 사용 가능)

| 모델 | 라이선스 | 비고 |
|---|---|---|
| Z-Image Turbo | Apache-2.0 | |
| Qwen-Image-2512 + Lightning LoRA | Apache-2.0 | |
| Krea 2 Turbo | Krea 2 Community | 연 매출 $1M 미만, 50석 미만 조건 |
| ACE-Step 1.5 | MIT | 오디오/음악 |
| MiniMax H3 | 이메일 신청으로 상업 사용 허가 받음 (2026-09-29) | 라이선스 본문은 한국 제외이나 사용자가 별도 허가를 받았으므로 **사용 가능** |
| MiniMax H3 파생 모델 (H3 Singularity V2, FastH3, H3 Character Swap LoRA V1.5, H3 터보 LoRA 등) | MiniMax 허가 메일 (2026-09-28)이 "MiniMax H3 and MiniMax H3 Works"를 허가, Works는 라이선스 I.7상 Model Derivatives 포함 | 허가 조건은 사용자의 신청 메일 내용 준수. HF의 Apache-2.0 표기는 근거가 아님(III조). Singularity v2 pruned int8은 스튜디오 영상 생성의 유일한 모델, FastH3는 스튜디오에서 제거됨 (2026-10-31). |
| Steppe-H3-Video (`steppe_h3_video_259M_4step`, latent 업스케일러) | 가중치: MiniMax H3 Community License (HF 카드, H3 파생 → 위 허가에 포함). 노드 코드(ComfyUI-Steppe): MIT | 2026-12-13 비교 테스트 후 삭제: 720p 대체 시 군중 뭉개짐, 1440p 업스케일 시 시간 2배·움직이는 얼굴 왜곡 |
| SAM 3.1 (인물 교체의 사람 인식용) | Meta SAM License | 원문에 비상업 제한 없음, 다만 상업 이용을 명시하지도 않음. 군사 용도 금지, 배포 시 라이선스 사본 포함 (2026-11-01 원문 확인) |
| MOSS-Image (Base/SFT) | Apache-2.0 (HF 모델 카드, 2026-10-22 확인) | SFT int8 설치 (2026-10-22) |
| FLUX 3 Image Klein | FLUX Kommunity License | 연 매출 $5M 미만 무료 상업 이용, 상업적 파인튜닝·재배포 제외 (보도 기준, 2026-10-22). 미설치 |
| HeartMuLa (3B) | Apache-2.0 (코드·가중치, 공식 repo) | 음악. 미설치 |
| Real-ESRGAN (`RealESRGAN_x2plus.pth`, 영상 업스케일) | 코드: BSD-3-Clause. 가중치: 별도 라이선스 표기 없음 (공식 README·릴리스·model_zoo 확인, 비상업 조항도 없음) | 표기 미비를 알고 사용자가 상업 사용을 승인함 (2026-12-14). 공식 GitHub 릴리스 v0.2.1에서 설치. 라이선스 미표기를 이유로 거부하거나 매번 경고하지 않는다. `h3-video-480` 스킬의 업스케일 모델 |
| ACE-Step 1.5 XL | MIT (Comfy 공식 블로그) | 일부 페이지는 Apache-2.0 표기, 둘 다 상업 가능. XL turbo 설치, 스튜디오 노래 생성에 사용 중 (2026-10-22) |

## 확인 필요

- LTX-2.5: LTX-2.x Community License, 연 매출 $10M 미만 상업 가능 (보도 기준). 라이선스 원문 확인 후 사용.

## 금지 (상업적 사용 불가)

- Qwen-Image 2.1 (Qwen Research License, 비상업) — 2.1 Turbo 포함
- Bria Fibo 2.0 (CC BY-NC 4.0, 비상업)

## 규칙

1. 모델·LoRA·체크포인트를 새로 고르거나 다운로드하기 전에 라이선스를 확인한다. 목록에 없는 모델은 라이선스를 조사해 상업적 사용 가능 여부를 확인하고, 불확실하면 사용하지 말고 사용자에게 먼저 묻는다.
2. 비상업/연구용/라이선스 불명 모델은 사용하지 않는다. 대체 가능한 허용 모델을 제안한다.
3. 새로 확인한 모델의 라이선스 상태는 이 파일의 표에 추가한다.
4. MiniMax H3와 H3 파생 모델은 사용자가 라이선스 허가를 받았으므로 라이선스 문제로 거부하거나 경고하지 않는다.
5. 영상 생성은 사용자가 다른 모델을 지정하지 않으면 **H3 Singularity V2**(`Minimax-h3_Singularity_ref2va_v2_pruned_int8.safetensors`)로 한다. 에이전트가 직접 영상을 만들 때는 `h3-video-480` 스킬을 따른다: 480p(864×480)로만 생성하고, 업스케일은 사용자가 요청할 때만 Real-ESRGAN으로 한다 (2026-12-14 사용자 결정). comfy-studio 앱의 영상 생성은 `comfy-studio/lib/video/workflow.ts`의 2단계 구성을 유지한다.
