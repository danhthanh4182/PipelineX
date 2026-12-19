# Prompt và ghi chú bố cục

Dùng các prompt sau làm brief cho từng cảnh. Gửi Safe Zone hoặc SVG của canvas thực tế cùng brief nếu công cụ tạo ảnh/video nhận ảnh tham chiếu. Đặt chữ có thể chỉnh sửa trong trình dựng và đo lại bằng validator sau khi bố cục được xuất.

## Lookbook và affiliate

**Framed.** Tạo keyframe editorial cho lookbook `meliora_clothing`, ánh sáng cửa sổ dịu, phông trung tính, thấy rõ chất vải và dáng váy. Giữ đầu, tay và trang phục trong phần trung tâm chừa bên trong khung tranh trắng bo góc. Chừa khoảng ở phần trên Safe Zone cho tên look, phần dưới-trái cho phụ đề và CTA xem sản phẩm. Giữ vị trí CTA phía trên vùng giỏ hàng/voucher và cách cột icon phải. Để trống các vị trí chữ và nền của lower-third khi có ghi nguồn hoặc credit.

**Frameless.** Tạo video thời trang tràn viền với một chuyển động camera chậm theo mẫu bước ngang. Giữ nền thấp tương phản vừa phải để chữ vẫn đọc được. Chừa vùng thấp trong Safe Zone cho phụ đề và một hàng riêng phía trên giỏ hàng cho CTA. Dùng guide để mẫu và sản phẩm không trôi sang cột icon. So lại crop ở FHD, QHD và UHD. Dựng một bố cục riêng khi chuyển từ 9:16 sang 16:9.

## Tin tức công nghệ

**Framed.** Tạo phông tối trung tính, kết cấu nhẹ và điểm nhấn công nghệ tinh tế. Chừa một hàng header/tag phía trên, vùng giữa cho screenshot hoặc đồ thị trong viền tranh, hàng nguồn dưới hình, phụ đề bên dưới nguồn và CTA ở phần dưới-trái. Giữ phần chữ, trục, chú giải và số quan trọng trong Safe Zone. Với affiliate, đặt CTA trên giỏ hàng Shopee, để vùng cột phải thoáng. Đặt logo, số liệu và nội dung nguồn bằng layer sau khi kiểm chứng.

**Frameless.** Tạo B-roll công nghệ tràn viền, dùng chuyển động nhẹ để vùng header, nguồn và phụ đề ổn định. Cho screenshot hoặc biểu đồ chiếm vùng giữa, giữ trục và chú giải cách mép. Chừa các vùng header/tag, lower-third nguồn, phụ đề và CTA, cân bằng về chiều dọc để phụ đề gần chân khung mà vẫn trong Safe Zone. Với YouTube ngang, chừa góc dưới phải và thiết kế 20 giây cuối quanh vị trí End Screen. Kiểm lại nhãn và CTA ở FHD, QHD, UHD và các crop preview liên quan.

## Đọc guide

- Mảng đỏ chỉ vùng UI cần chừa. Đường xanh lá là Safe Zone. Nét trắng là khung xuất của biến thể `framed`. Với `reels_ig`, đường xanh lam là crop giữa 1:1 và đường tím là crop giữa 3:4.
- Các mép UI là quy ước bố cục của skill. Kiểm tra preview trên thiết bị đích khi chữ dài, UI cột phải thay đổi hoặc giỏ hàng hiển thị voucher nhiều dòng. Với Shopee, dùng mẫu có hàng CTA riêng bên trên `y=1400` ở FHD dọc và kiểm tra mép phải. Ở QHD và UHD, quy đổi ngưỡng dọc theo chiều cao canvas.

## Watermark và End Screen YouTube

Skill chừa góc dưới phải từ `x/W=0.86` và `y/H=0.84` trên cả hai profile ngang như một vùng dự phòng nội bộ. Mép chạm vùng watermark được chấp nhận. Phần giao có diện tích dương bị báo lỗi. Guide ngang thể hiện vùng dự phòng bằng màu đỏ và thể hiện Safe Zone End Screen bằng đường vàng. Nét xanh lá và vàng có thể trùng nhau khi dùng `youtube_endscreen_safe`.

Với `youtube_16x9`, box có `end` đúng thời điểm `durationSeconds - 20` kết thúc trước phần End Screen. Box kéo dài qua mốc áp dụng vùng `youtube_endscreen_safe` trong gate. Box không khai báo thời gian được xem là hiển thị suốt clip. Với clip ngắn hơn 20 giây, vùng dự phòng áp dụng trên toàn timeline. Đây là chính sách bố cục bảo thủ của skill. YouTube cho phép đặt End Screen trong 5–20 giây cuối trên video dài ít nhất 25 giây và ẩn watermark khi End Screen hiện. Kiểm lại vị trí từng card trong YouTube Studio vì vùng chữ giữ chỗ và vị trí card thực tế phụ thuộc mẫu được chọn. [End Screen của YouTube](https://support.google.com/youtube/answer/6388789), [Watermark kênh](https://support.google.com/youtube/answer/10456525)

## Audit kỹ thuật

| Điểm kiểm | Quy tắc áp dụng |
| --- | --- |
| Biên và subpixel | Lề tỷ lệ đổi thành pixel bằng làm tròn gần nhất, nửa pixel làm tròn lên. Validator dùng số hữu tỷ cho tọa độ box và phép scale. Mép đúng giới hạn đạt, mép vượt dù dưới 1 px bị báo với độ lệch và tỷ lệ theo chiều canvas. |
| Kích thước đầu ra | Kích thước lẻ hạ xuống số chẵn rồi mới tính lề, tỷ lệ và tên file. Canvas vuông dùng bảng ngang. Hướng profile sai trả exit `2`. Canvas quá nhỏ để inset khung sẽ báo lỗi khi tạo guide hoặc render. |
| Căn crop | Video được center crop dựa trên tỷ lệ hiển thị nguồn và đặt SAR về 1. Phép scale quy đổi nguồn full-range về dải limited cho H.264/yuv420p. Box cung cấp cho gate phải đo sau crop. Khi scale box, dùng `sourceSize` cùng hướng và so lại cảnh có bố cục thay đổi. |
| Khung và guide | Inset, nét viền và bán kính tăng theo cạnh ngắn. Viền trắng dùng `drawbox` cho phần thẳng và overlay alpha cho góc bo. Tọa độ overlay bù lưới chẵn của yuv420p. Viền chỉ có trong framed và debug. |
| Audio | Map audio stream đầu tiên theo kiểu tùy chọn. Có audio thì mã hóa AAC; nguồn câm cho MP4 chỉ có video. Debug luôn im tiếng. Cần dựng sẵn nội dung phụ đề vào hình nếu muốn phần chữ xuất hiện trong MP4. |
| Render UHD | FFmpeg giải mã và scale một lượt rồi tách ba nhánh trong cùng filtergraph. Mặc định hai thread cho mỗi encoder và filtergraph, preset phát hành `veryfast` ở cỡ UHD, debug `ultrafast`. Có thể hạ `SAFEZONE_THREADS` hoặc chỉnh `SAFEZONE_X264_PRESET` khi đo RAM, tốc độ và chất lượng trên clip thật. |
| Đầu ra và chạy lại | Renderer ghi vào thư mục khóa trước và phục hồi bản cũ nếu bước thay thế file báo lỗi. Adapter ghi từng lượt vào thư mục riêng rồi đổi manifest sau khi đủ bộ ba. Sau khi dừng cưỡng bức, chỉ xử lý thư mục lock khi đã kiểm tra encoder đã thoát. |
| CLI | Python 3.10+, Bash, FFmpeg với `libx264`, AAC và bộ lọc nêu trong SKILL.md. Node 18+ cho adapter và smoke job. Packaging dùng `zipfile` của Python. `ffprobe` hữu ích khi đối chiếu thời lượng, codec và kích thước. |

## Giả định PipelineX

1. Job hợp lệ lấy MP4 đã hoàn tất từ pipeline và mang theo box sau crop, kể cả `durationSeconds` chính xác khi có mốc thời gian. Chưa xác minh nguồn tọa độ box tự động từ Remotion hoặc thời điểm các file sẵn sàng để hậu xử lý.
2. Đây là hợp đồng handoff v1 của skill. Chưa xác minh PipelineX có producer `job.json`, consumer cho `safezone.manifest.json`, hoặc hook sẵn trong queue/CI. Chọn bước gọi riêng và đấu nối có chủ đích khi triển khai tích hợp.
3. Runner triển khai cần có Bash, Node, Python, FFmpeg và quyền đọc/ghi vào thư mục job. Chưa benchmark tải 4K đồng thời, quota lưu trữ hoặc chính sách giữ các lượt render. Mỗi manifest trỏ tới đúng bộ ba của một lượt chạy.

Đã đối chiếu nhánh `pipelinex` tại commit `37bd2d9`. `NewsVideo` và `ShortVideo` lần lượt dùng 1920×1080 và 1080×1920. Backend quy ước `video.mp4` và `short.mp4` trong workdir của video. [Compositions](https://github.com/danhthanh4182/PipelineX/blob/37bd2d9fd32ecccd9989eb4857f268ac7b9684c9/renderer/src/Root.tsx), [Pipeline backend](https://github.com/danhthanh4182/PipelineX/blob/37bd2d9fd32ecccd9989eb4857f268ac7b9684c9/modules/video/backend/pipeline.ts)
