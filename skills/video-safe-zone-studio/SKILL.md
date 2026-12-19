---
name: video-safe-zone-studio
description: >-
  Thiết kế và kiểm tra Safe Zone cho lookbook thời trang, video affiliate và tin tức công nghệ
  dọc 9:16 hoặc ngang 16:9 ở FHD, QHD và UHD. Dùng để chuẩn bị prompt, kiểm tra tọa độ chữ,
  phụ đề, nguồn và CTA, tạo guide SVG, hoặc xuất MP4 framed và frameless từ một video đã dựng.
  Hỗ trợ TikTok, Instagram Reels, Facebook Reels, YouTube Shorts, Shopee Video và YouTube ngang.
---

# Video Safe Zone Studio

Dùng skill khi cần bố trí nội dung tránh UI hoặc xuất hai biến thể từ video đã dựng. Dùng công cụ dựng gốc để tạo chữ, phụ đề, đồ họa, timeline hoặc chuyển vị trí phần tử đã ghi vào hình. Đăng video và thiết lập End Screen thực hiện trong trình biên tập của nền tảng.

## Chọn canvas, profile và biến thể

- Chọn `fhd_9x16`, `qhd_2k_9x16`, `uhd_4k_9x16`, `fhd_16x9`, `qhd_2k_16x9`, `uhd_4k_16x9` hoặc `--size WxH`. Mặc định là FHD dọc. Với `--size`, làm tròn từng chiều xuống số chẵn rồi chọn bảng ngang khi `width >= height`.
- Với dọc của Điểm Tin Công Nghệ, chọn `diemtin_tight`: giao chặt overlay Instagram/TikTok/Shorts + preset bản tin, chữ quan trọng x120–780, trên y250, đáy y1440, đáy phụ đề khoảng y1416 trên 1080×1920 (mẫu `templates/sample-diemtin-tight.json`, gate `scripts/safe-zone-gate.mjs` ở gốc repo). Profile này chặt hơn `universal`; không dùng `universal` để duyệt sản xuất tin tức.
- Với dọc khác, chọn `universal` nếu cần một bản dùng chung. Dùng `tiktok`, `reels_ig`, `shorts`, `facebook_reels` hoặc `shopee_video` khi dựng riêng từng nền tảng. Nếu đăng chung cả Shopee, kiểm tra cùng bố cục với `universal` và `shopee_video`, giữ mép dưới của chữ, phụ đề và CTA trước `y=1400` trên FHD dọc, tương đương `y/H < 1400/1920`. Ưu tiên bản `frameless` cho bản dùng chung khi khung `universal` có thể chạm vùng giỏ hàng Shopee.
- Với Reels, kiểm tra thêm vùng giữa 1:1 và 3:4 cho thumbnail/chủ thể/tiêu đề lưới. Ở FHD dọc, hai cửa sổ lần lượt là `y=420…1500` và `y=240…1680`. Cặp guide sinh với `reels_ig` có cả hai vùng crop.
- Với ngang, `youtube_16x9` dùng lề thường và chuyển sang lề End Screen cho box xuất hiện trong 20 giây cuối. `youtube_endscreen_safe` áp dụng lề chặt hơn cả clip. Cả hai chừa watermark góc dưới phải, và viền `framed` luôn nằm trong vùng End Screen của skill. Đọc [ghi chú YouTube](references/prompts.md#watermark-và-end-screen-youtube) trước khi đặt card thật.
- `framed` hợp với lookbook editorial hoặc phần mở đầu tech có screenshot. Giữ mặt, dáng trang phục và chữ quan trọng cách nét viền một khoảng vừa đủ. `frameless` hợp với chuyển động tràn khung, chi tiết trang phục hoặc B-roll/biểu đồ cần diện tích. Căn cả hai bằng SVG hoặc bản debug.

Đọc [safe-zones.json](references/safe-zones.json) để lấy danh sách tỷ lệ và preset. Dùng [prompts.md](references/prompts.md) cho mẫu prompt, quy tắc UI và audit.

## Bố cục và gate

1. **Lookbook/affiliate.** Dùng [mẫu chiến dịch](templates/campaign-props.json) cho `meliora_clothing`. Đặt tên look ở vùng trên, giữ chủ thể trong phần trung tâm và đủ khoảng cho trang phục chuyển động. Đặt CTA trên vùng giỏ hàng, ưu tiên nửa trái. Chừa một hàng riêng cho phụ đề khi có lời thoại.
2. **Tin tức công nghệ.** Đặt header/tag trong vùng trên an toàn. Dùng phần giữa cho B-roll, screenshot hoặc biểu đồ. Đặt lower-third nguồn ngay dưới hình hoặc cạnh hình, vẫn đọc được khi thu nhỏ. Đưa phụ đề xuống vùng thấp nhất còn an toàn, chừa khoảng giữa phụ đề và CTA. Nếu chật, rút câu hoặc tách CTA sang nhịp khác để giữ phụ đề gần vị trí tự nhiên. Dùng mẫu [dọc](templates/sample-tech-news.json), [Shopee](templates/sample-tech-news-shopee.json) hoặc [YouTube ngang](templates/sample-youtube-16x9.json).
3. **Đo trên bố cục xuất.** Dùng tọa độ pixel gốc trên-trái sau center crop. Mỗi box cần `{id,x,y,w,h}` và bao hết chữ, nền pill, viền, bóng cùng phạm vi chuyển động của phần tử. Dùng box cho từng keyframe/cảnh hoặc bao toàn bộ chuyển động. Khi đổi độ phân giải cùng hướng với bố cục co giãn tương ứng, khai báo `sourceSize` hoặc `--from-size WxH` để quy đổi box. Kiểm tra lại khi đổi hướng hoặc đổi crop.
4. **Validate rồi render.** Toàn bộ box phải nằm trong vùng áp dụng. Box chạm đúng mép được chấp nhận. Exit `1` là lỗi bố cục, exit `2` là lỗi dữ liệu hoặc tham số. Đọc tên box và cạnh vượt, dịch vào trong hoặc giảm kích thước, rồi chạy lại. Xem bản `debug_<size>.mp4` ở kích thước điện thoại hoặc preview YouTube Studio trước khi dùng `framed` hoặc `frameless`.

CLI nhận mảng box qua stdin hoặc `--boxes FILE`. File JSON cũng có thể là đối tượng chứa `boxes` cùng `platform`, `preset` hoặc `size`, `sourceSize` và `durationSeconds`. Mỗi box có thể kèm `start` và `end` tính từ đầu video, theo đoạn `[start,end)`. Khai báo thời lượng MP4 thực tế để dùng các mốc này. Box thiếu mốc được tính suốt clip.

## Lệnh

Chạy từ thư mục skill. Cần Python 3.10+, Bash, FFmpeg có `libx264`, bộ mã hóa AAC và các bộ lọc `scale`, `crop`, `drawbox`, `overlay`. Đóng gói và adapter cần Node.js 18+. Trên Windows dùng Git Bash và các executable native trên `PATH`. Có thể chỉ định `SAFEZONE_PYTHON`, `SAFEZONE_FFMPEG` hoặc `SAFEZONE_BASH` bằng đường dẫn đến executable tương ứng.

```bash
python3 scripts/validate_safe_zone.py universal --preset fhd_9x16 --boxes templates/sample-boxes-valid.json
python3 scripts/validate_safe_zone.py shopee_video --preset uhd_4k_9x16 --from-size 1080x1920 --boxes templates/sample-tech-news-shopee.json
python3 scripts/validate_safe_zone.py --boxes templates/sample-youtube-16x9.json
python3 scripts/validate_safe_zone.py reels_ig --preset qhd_2k_9x16 --guides ./out/guides
bash scripts/render_dual.sh ./short.mp4 ./out universal --preset qhd_2k_9x16
node scripts/pipelinex_adapter.mjs templates/pipelinex-job.sample.json --check
node scripts/pipelinex_adapter.mjs job.json
bash scripts/package_skill.sh --smoke-only
bash scripts/package_skill.sh
```

Hai MP4 phát hành dùng H.264/yuv420p, dải màu limited, vuông pixel và có AAC khi nguồn có audio. Video debug im tiếng và hiện đường biên. Hai SVG trong `assets/` là guide `universal` FHD dọc, có thể thay bằng guide đúng canvas bằng lệnh `--guides`.

## PipelineX

Đặt thư mục ở `skills/video-safe-zone-studio/` hoặc gọi standalone sau khi Remotion xuất MP4. Xem [job mẫu](templates/pipelinex-job.sample.json). Job nhận `input`, `outputDir` và một trong `boxes` hoặc `boxesFile`. Đường dẫn trong job tính từ thư mục chứa `job.json`. Có thể truyền `platform`, `preset` hoặc `size`, `sourceSize` và `durationSeconds`. `--check` chạy gate độc lập với media. Job thật cần MP4 đầu vào đã dựng.

Adapter dùng đúng profile và kích thước gate trả về, ghi mỗi lượt render vào thư mục con riêng, rồi cập nhật `outputDir/safezone.manifest.json` khi đủ ba MP4. Đọc `outputs.frameless`, `outputs.framed` và `outputs.debug` tương đối từ thư mục chứa manifest. Dùng `outputDir` riêng cho mỗi job nếu có nhiều job chạy đồng thời. Các job dùng chung `outputDir` đọc manifest của lượt hoàn thành gần nhất.

Vị trí tích hợp là bước hậu xử lý sau `video.mp4` hoặc `short.mp4`. Dùng thư mục đầu ra riêng như `safezone/` và tiếp tục đưa MP4 gốc vào các bước của PipelineX đang chạy. Xem [audit và giả định tích hợp](references/prompts.md#giả-định-pipelinex) trước khi nối đầu ra mới vào worker.
