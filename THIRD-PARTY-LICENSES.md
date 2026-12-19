# Third-party runtime licenses

This project does not bundle these runtimes or their binaries. Install each from its upstream source/package manager and follow the license shipped with that version.

- **NumPy** — BSD 3-Clause; <https://numpy.org/license.html>.
- **Pillow** — HPND license; <https://github.com/python-pillow/Pillow/blob/main/LICENSE>.
- **OpenCV** (`opencv-python-headless`) — Apache License 2.0; <https://github.com/opencv/opencv/blob/4.x/LICENSE>.
- **FFmpeg** — LGPL 2.1+ or GPL 2+ depending on the build configuration and enabled codecs. This project invokes a system FFmpeg binary but does not redistribute one. Confirm your binary’s configuration and license before redistributing it; `ffmpeg -L` and `ffmpeg -buildconf` provide details.
- **Optional Real-ESRGAN NCNN Vulkan** — separate upstream project and model-weight licenses apply; it is not bundled or required. <https://github.com/xinntao/Real-ESRGAN>.
- **Noto Serif CJK SC and Inter** — SIL Open Font License 1.1; fonts are not bundled. See `fonts/README.md` and `fonts/OFL.txt`.
