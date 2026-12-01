<div align="center">
  <img src="artwork/examples/logo_dark.png" width="390" alt="ERROR OS wordmark">
  <br>
  <strong>HYPEROS REBUILD PIPELINE</strong>
  <br>
  <em>BREAK THE BASE. KEEP THE CONTROL.</em>
</div>

# Error OS — Xiaomi HyperOS, rebuilt with intent

**ErrorOS-Hyper turns a supported Xiaomi HyperOS Recovery OTA into a patched, flashable ROM package.** It is a builder pipeline—not an AOSP source build and not a universal ROM port.

[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-white?style=flat-square)](LICENSE)
[![ROM build](https://img.shields.io/github/actions/workflow/status/NVT-Master/ErrorOs-Hyper/build.yml?branch=main&label=ROM%20build)](https://github.com/NVT-Master/ErrorOs-Hyper/actions/workflows/build.yml)

**Language / Ngôn ngữ:** [Tiếng Việt](#vietnamese) · [English](#english)
**Jump to / Đi nhanh:** [Quickstart](#quickstart) · [Compatibility](#compatibility) · [Safety](#flash)

> [!IMPORTANT]
> **Use a full Recovery OTA `.zip`.** Fastboot image archives such as `*_images_*.tgz` are not accepted by the current unpacker. Unlock the bootloader and back up your data before flashing.

## Quickstart

### GitHub Actions — no local Linux setup

1. Open [Actions → Error OS ROM Build](https://github.com/NVT-Master/ErrorOs-Hyper/actions/workflows/build.yml) and choose **Run workflow**.
2. Set `input_url` to a direct link for a supported Recovery OTA `.zip`.
3. Choose `root` (default, SukiSU) or `kaorios` (no root).

GitHub runs the build inside an Arch Linux container. A successful build writes a flashable ZIP to `out/` and attempts the configured uploads.

### Local build — Arch Linux

```bash
git clone https://github.com/NVT-Master/ErrorOs-Hyper.git
cd ErrorOs-Hyper
bash setup.sh
# Replace this with a local Recovery OTA ZIP path or a direct OTA ZIP URL.
bash build.sh ./path/to/recovery-ota.zip
```

`build.sh` validates and extracts the ROM, applies the selected patches, then calls `packROM.sh` and `uploadROM.sh`. You do not need to run those scripts separately.

<a id="vietnamese"></a>

## Tiếng Việt

Error OS dành cho người muốn **tùy biến firmware Xiaomi HyperOS mà không phải build Android từ source**. Pipeline nhận Recovery OTA, xác định target Android, áp dụng các gói mod rồi đóng gói ROM flash được.

<a id="compatibility"></a>

### Hỗ trợ / Compatibility

| Android | Nhánh HyperOS trong target config | Trạng thái |
|---|---|---|
| 15 | OS2, OS3 | Stable |
| 16 | OS1–OS4 | Stable |
| 17 | OS4–OS6 | Experimental — chưa xác minh runtime trên ROM Android 17 thật |

Registry `bin/ddevice/data/devices.json` có **450 codename entries để nhận diện thiết bị**. Con số này không đồng nghĩa mọi thiết bị đã được build, flash hoặc kiểm thử thực tế. Bản thân base ROM, phân vùng và kernel vẫn ảnh hưởng đến khả năng tương thích.

**Định dạng đầu vào:** ZIP có `payload.bin`, bộ `*.new.dat.br`/transfer-list, hoặc các phần `super.img.*`. Fastboot `*_images_*.tgz` hiện không được hỗ trợ.

<a id="what-changes"></a>

### Những gì được tùy biến / What changes

- **Target Android:** chọn patch branch tương ứng với Android 15/16/17; Android 17 vẫn experimental.
- **Thông báo:** có các patch FCM/PowerKeeper và Android 17 SystemUI; kết quả cần được xác nhận trên đúng base ROM.
- **Root mode:** SukiSU được tích hợp khi chọn `root`; `kaorios` là lựa chọn không root.
- **Power tuning:** cấu hình hiện tại đặt giới hạn app nền `10`; CPU cap `90%` được đánh dấu thử nghiệm. Không coi đây là cam kết tiết kiệm pin—HAL/kernel và từng thiết bị có thể cho kết quả khác nhau.
- **Artwork:** dùng wordmark, wallpaper và boot animation Error OS trong `artwork/` và các gói mod tương ứng.

<a id="build-flow"></a>

### Luồng build / Build flow

```mermaid
flowchart LR
    A[Recovery OTA ZIP] --> B[Validate and detect]
    B --> C[Extract partitions]
    C --> D[Apply target patches]
    D --> E[Repack super image]
    E --> F[Create flashable ZIP]
    F --> G[Flash and verify on device]
```

<a id="flash"></a>

### Flash và kiểm tra / Flash and verify

1. Xác nhận codename, Android target và base ROM đúng với thiết bị.
2. Mở khóa bootloader; sao lưu dữ liệu trước khi flash.
3. Dùng gói ZIP trong `out/` bằng recovery tương thích, hoặc dùng fastboot installer đi kèm nếu phù hợp với thiết bị.
4. Sau khi boot, kiểm tra Wi‑Fi, SIM, Settings, Google services, thông báo, root/toolbox theo mode đã chọn.

> [!WARNING]
> Flash sai gói hoặc sai thiết bị có thể làm máy không khởi động hoặc mất dữ liệu. Error OS không phải sản phẩm chính thức của Xiaomi, Nothing hay Google. Bạn tự chịu trách nhiệm về thiết bị và bản sao lưu của mình.

<a id="limits"></a>

### Giới hạn / Limits

- Chỉ nhắm tới firmware Xiaomi HyperOS; không phải builder cho Samsung, OPPO, Pixel hay ROM AOSP tổng quát.
- Android 17 đang ở trạng thái experimental. Build thành công không đồng nghĩa đã xác minh boot và mọi tính năng trên thiết bị thật.
- Một codename có trong registry chỉ hỗ trợ nhận diện; không phải chứng nhận tương thích.
- Dùng full Recovery OTA ZIP; gói fastboot `.tgz` không phải đầu vào của pipeline hiện tại.

<a id="checks"></a>

### Kiểm tra công cụ / Tool tests

```bash
python -m unittest discover -s tests -v
```

Các unit test bao phủ một số patcher và công cụ đóng gói; chúng không thay cho kiểm thử flash/boot trên thiết bị.

<a id="english"></a>

## English

Error OS is a **builder-first Xiaomi HyperOS customization pipeline**. It accepts supported Recovery OTA ZIP layouts, detects the Android target, applies patches, and creates a flashable package. It does not build AOSP from source and is not a universal ROM port.

### Build it

- **GitHub:** open [Error OS ROM Build](https://github.com/NVT-Master/ErrorOs-Hyper/actions/workflows/build.yml), choose **Run workflow**, provide a direct Recovery OTA `.zip` URL, then choose `root` or `kaorios`.
- **Locally:** use Arch Linux, run `bash setup.sh`, then `bash build.sh ./path/to/recovery-ota.zip`. The build script packs the flashable ZIP into `out/` automatically.

### Support and limits

- Android 15 (HyperOS OS2/OS3) and Android 16 (OS1–OS4) are marked stable in target config.
- Android 17 (OS4–OS6) is experimental and has not been runtime-validated on a real Android 17 ROM.
- The 450-entry device registry is for codename detection, not a list of tested devices.
- Supported inputs are Recovery OTA ZIP layouts containing `payload.bin`, `.new.dat.br` data, or split `super.img.*`. Fastboot `*_images_*.tgz` archives are not supported.
- CPU frequency capping is experimental; behavior and battery impact vary by device and vendor services.

### Flash safely

Verify the codename and Android target, unlock the bootloader only if you understand the consequences, and back up your data. A successful build is not proof of device-level compatibility. Error OS is not affiliated with Xiaomi, Nothing, or Google.

## License and credits

Licensed under [GPL-3.0-or-later](LICENSE). See [NOTICE.md](NOTICE.md) for upstream credits and third-party notices.
