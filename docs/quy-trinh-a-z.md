<!-- Made by scripts/skill_files.py from docs/workflow.json. Do not edit. -->
# Từ ý tưởng tới ra mắt, từng bước

Chép câu trong khung xám, điền chỗ trong ngoặc vuông, gửi cho AI. Làm từng bước một. Ở mỗi cửa duyệt, AI phải dừng chờ bạn.
BRAND là thư mục của thương hiệu. Bản tiếng Anh cho AI đọc: [workflow.md](../skills/es-brand-identity/workflow.md).

Muốn chạy cả quy trình bằng một câu:

```text
Dùng es-brand-identity, đi theo workflow.md từ bước 1. Xong mỗi bước thì cho tôi xem kết quả và nói bước kế là gì. Dừng ở mỗi chỗ cần tôi duyệt.
```

![Repo DESIGN:OS nào lo khâu nào](so-do-quy-trinh.svg)

## Hiểu

### 1. Cài đặt

**Bạn nói**

```text
Cài design-os-brand và design-os-origami từ github.com/jangtrinh, cùng skill es-brand-identity cho AI tôi đang dùng. Chạy kiểm ví dụ Lưng Đèo. Rồi báo tôi cái gì chạy được, cái gì máy này còn thiếu. Muốn cài thêm chương trình khác thì hỏi tôi trước.
```

- **AI làm**: Làm theo phần Install trong README. Chạy `design-os-brand -C examples/lung-deo validate`, rồi `design-os-brand profiles`.
- **Bạn nhận**: Công cụ chạy được
- **Xong khi**: `validate` in ra `ok`. Chương trình nào thiếu thì được gọi tên: librsvg, Poppler, Blender, hồ sơ màu của máy in, và Node cho bước 13.
- **Bạn quyết**: Cho cài thêm gì
- **Repo lo việc này**: design-os-brand, design-os-origami

### 2. Mở hồ sơ thương hiệu

**Bạn nói**

```text
Dùng es-brand-identity, đi theo workflow.md từ bước 2. Tôi muốn làm thương hiệu cho [món gì], tên [tên, hoặc chưa có]. Bán cho [ai], ở [đâu], giá khoảng [bao nhiêu]. Điều khác biệt có thật: [một điều]. Hỏi tôi tối đa năm câu còn thiếu, mỗi câu kèm vài lựa chọn. Cái gì tôi chưa biết thì ghi là chưa biết, đừng bịa.
```

- **AI làm**: Chạy `design-os-brand -C BRAND init`, ghi phần `foundation` vào hồ sơ, điều chưa ai biết thì liệt kê ở `unknown`. Đã có logo sẵn thì ghi vào `today`: giữ gì, bỏ gì. [Bảng trường](../skills/es-brand-identity/contract.md) có đủ tên từng trường. Trường bắt buộc mà chưa có câu trả lời thì ghi ô trống như [TÍNH CÁCH], cửa duyệt sẽ chờ nó. Rồi chạy `design-os-brand -C BRAND status`.
- **Bạn nhận**: `brand.json`: khách, lời hứa, bằng chứng, tính cách, điều từ chối
- **Xong khi**: Mỗi bằng chứng là một điều kiểm được, và `status` chỉ ra bước kế.
- **Bạn quyết**: Đây có đúng là thương hiệu của tôi, bằng lời của tôi?
- **Cửa duyệt**: nền tảng (`foundation`)
- **Repo lo việc này**: design-os-brand

### 3. Kệ hàng và cái tên

**Bạn nói**

```text
Trước khi vẽ, cử hai người đi tìm hiểu riêng. Một người xem mười sản phẩm đứng cạnh món của tôi và nói chúng có chung thói quen gì. Một người soát tên [tên]: đọc lớn, bỏ dấu, đọc sai một dấu, và ai đang dùng rồi. Ý nào cũng kèm đường dẫn. Không tìm thấy thì nói không tìm thấy.
```

- **AI làm**: Làm theo concepts.md, phần 1 và 4, cùng tài liệu soát tên trong bộ skill.
- **Bạn nhận**: Ghi chép kèm đường dẫn trong `refs/`
- **Xong khi**: Có danh sách cách đọc xấu của tên, hoặc ghi rõ là không thấy. Đây là soát sơ bộ, không phải tư vấn pháp lý.
- **Bạn quyết**: Giữ tên hay đổi tên
- **Repo lo việc này**: design-os-brand, design-os-knowledge-builder

### 4. Gu

**Bạn nói**

```text
Đây là năm thứ tôi thích và hai thứ tôi ghét: [ảnh hoặc đường dẫn]. Với từng cái, hỏi tôi thích đúng điểm nào. Rồi viết gu của tôi thành ba đến năm câu mà người khác có thể cãi lại, và đọc lại cho tôi sửa.
```

- **AI làm**: Ghi phần `taste` vào hồ sơ: `heroes` kèm lý do từng cái, một `lane`, và các `vetoes`. Mỗi hero là một tấm ảnh trong `refs/`, chủ thương hiệu chỉ tả bằng lời thì tìm ảnh cho đúng. Các câu về gu để trong `refs/taste.md`.
- **Bạn nhận**: `taste` trong `brand.json`
- **Xong khi**: Lý do nào cũng chỉ vào thứ nhìn thấy được. Hiện đại hay cao cấp không phải lý do.
- **Bạn quyết**: Đây có đúng gu của tôi?
- **Cửa duyệt**: gu (`taste`)
- **Repo lo việc này**: design-os-brand

## Nhận diện

### 5. Logo

**Bạn nói**

```text
Cho tôi ba ý logo khác hẳn nhau, vẽ một màu, chưa cần trau chuốt. Đưa từng cái cho hai người không biết gì xem: không tên, không câu chuyện, xem thẳng, lật, ngược, xoay và thu nhỏ. Có một người thấy thô tục hay xui là bỏ luôn ý đó, đừng chỉnh. Cho tôi xem các ý còn lại cạnh nhau, kèm lời người lạ nói.
```

- **AI làm**: Ghi vào `surfaces` những gì sẽ in: `id`, `object`, `material`, `process`, `mark_width_mm`. Khuôn bế để sau. Con dấu hay bảng hiệu chỉ mang logo thì ghi lý do vào `only_mark`, không phép kiểm nào chờ file in của nó. Vẽ từng ý bằng hình SVG, hoặc lấy chữ làm điểm đầu với `design-os-brand -C BRAND outline`. Chạy `design-os-brand -C BRAND look --idea FILE --idea FILE --out FOLDER`: `ideas-look.png` đặt các ý cạnh nhau, còn mỗi người lạ nhận một tấm có tên kết thúc bằng `-strangers.png`. Điền `mark` theo ý được chọn, rồi chạy `design-os-brand -C BRAND mark`.
- **Bạn nhận**: `mark/master.svg`, `checks/mark.svg`, `ideas-look.png`
- **Xong khi**: `mark` đạt ở cỡ in thật, và không người lạ nào đọc ra thứ thô tục.
- **Bạn quyết**: Chọn logo nào
- **Cửa duyệt**: logo (`mark`)
- **Repo lo việc này**: design-os-brand, design-os-knowledge-builder

### 6. Màu và chữ

**Bạn nói**

```text
Lấy màu từ một bức ảnh: [một nơi, món hàng, một chất liệu]. Không thêm màu ngoài họ đó, trừ khi người lạ nhìn là hiểu vì sao. Chọn hai phông vẽ đẹp các chữ ẫ ữ ợ Ằ và tôi được phép dùng để in. Cho tôi xem từng màu trên màn hình cạnh màu đó sau khi in.
```

- **AI làm**: Điền `colours`, `pairs`, `type`, và `press` cho từng món theo `design-os-brand profiles`. Chạy `design-os-brand -C BRAND colour` và `design-os-brand -C BRAND type`. Rồi cho xem `colours-look.png` từ `design-os-brand -C BRAND look --out FOLDER`.
- **Bạn nhận**: `colours`, `pairs`, `type`; phông chữ kèm giấy phép; `colours-look.png`
- **Xong khi**: Cả hai phép kiểm đạt, hoặc màu nào máy in không pha được thì có mực pha riêng.
- **Bạn quyết**: Màu, chữ, và trả tiền cho mấy mực
- **Cửa duyệt**: màu và chữ (`system`)
- **Repo lo việc này**: design-os-brand, design-os-knowledge-builder

## Bao bì

### 7. Dạng bao bì

**Bạn nói**

```text
Khoan vẽ hộp. Cử hai người đi tìm: một người tìm dạng, mở ra sao, thấy gì trước, dùng xong thành cái gì. Một người tìm họa tiết. Ví dụ có thật, kèm đường dẫn. Rồi cho tôi ba phương án trên bao bì đã gấp, đặt cạnh nhau, mỗi cái trả lời bốn câu trong concepts.md. Hộp chữ nhật có dải màu thì không tính.
```

- **AI làm**: Làm theo concepts.md, phần 1 và 2. Ghi mỗi phương án vào `surfaces` với một `id` riêng rồi vẽ phác như bước 8. Sau đó `design-os-brand -C BRAND compose` và `design-os-brand -C BRAND look --out FOLDER`: `packs-look.png` đặt các phương án đã gấp cạnh nhau, cùng một tỉ lệ. Phương án bị loại thì gỡ ra.
- **Bạn nhận**: Ba phương án đã gấp trên một hình
- **Xong khi**: Các phương án khác nhau ở cách mở, không chỉ ở màu.
- **Bạn quyết**: Chọn cái nào, hay làm hết
- **Repo lo việc này**: design-os-brand, design-os-origami

### 8. Khuôn bế và bản vẽ in

**Bạn nói**

```text
Làm phương án [số]. Bên trong đựng [khối lượng hoặc cỡ], in ở [xưởng, kiểu in, loại giấy]. Vẽ khuôn bế và gấp thử từng bước trên máy trước. Rồi mới đặt logo, chữ và họa tiết. Nếu hai tờ giấy đâm vào nhau hay lộ mặt trắng thì sửa khuôn, đừng che bằng hình.
```

- **AI làm**: Chạy `design-os-brand -C BRAND box`: lệnh này liệt kê từng mặt kèm kích thước. Hoặc vẽ tay với kiểu `drawn` và các `poses`. Viết `layout.json`, vị trí tính bằng mm từ góc trên bên trái của mặt. Rồi `design-os-brand -C BRAND compose` và `design-os-brand -C BRAND check`.
- **Bạn nhận**: `dieline.svg`, `layout.json`, `artwork.svg` cho từng món
- **Xong khi**: `artwork` không còn lỗi: tràn màu, nếp gấp, chỗ dán, chữ nhỏ nhất, khoảng trống quanh logo. Có người đã nhìn từng mặt của hộp đã gấp, vì công cụ không biết mặt nào đang lộn ngược.
- **Bạn quyết**: Xưởng in, loại giấy và cỡ
- **Repo lo việc này**: design-os-brand, design-os-origami, design-os-knowledge-builder

### 9. Nhãn và câu chữ

**Bạn nói**

```text
Viết chữ trên bao bì theo cách người mình nói thật. Đủ các mục luật nhãn Việt Nam đòi cho [loại hàng]. Cái gì tôi chưa đưa, như địa chỉ, số công bố, hạn dùng, thì chừa ô trống có tên. Đừng điền số nghe hợp lý. Soát tiếng Việt xong thì đưa tôi toàn bộ câu chữ trên một trang để đọc.
```

- **AI làm**: Làm theo tài liệu nhãn thực phẩm trong bộ skill và điền phần `label`. Con số khác trên bao bì, như một khẩu phần, thì ghi vào `other_amounts`; số nào không ghi ở đó sẽ bị báo lỗi. Trong thư mục design-os-vietnamese, chạy `python3 skills/vietnamese-ecommerce-retail/scripts/validate_copy.py --domain ecommerce WORDS.md`.
- **Bạn nhận**: Câu chữ trên một trang, và phần `label` của hồ sơ
- **Xong khi**: Không còn dòng `label-missing`. Ô trống nào cũng có tên trong ngoặc vuông, `design-os-brand -C BRAND validate` liệt kê ra, và file in chính phải chờ điền đủ. Bán ở nước khác thì phải tìm luật nước đó trước.
- **Bạn quyết**: Câu nào cũng đúng sự thật chưa?
- **Repo lo việc này**: design-os-brand, design-os-vietnamese, design-os-knowledge-builder

### 10. Phiếu thử và duyệt

**Bạn nói**

```text
Cho tôi xem phiếu thử của từng món, kèm ba con số sát giới hạn nhất. Nói thẳng cái gì chưa ai thử. Đừng duyệt giùm tôi.
```

- **AI làm**: Chạy `design-os-brand -C BRAND proof`, rồi `design-os-brand -C BRAND status`. Khi chủ thương hiệu trả lời, ghi lại nguyên văn bằng `design-os-brand -C BRAND approve`.
- **Bạn nhận**: Mỗi món một phiếu trong `proof/`
- **Xong khi**: Chủ thương hiệu đồng ý bằng lời của mình, hoặc cửa duyệt vẫn chờ. File đổi thì cửa duyệt mở lại.
- **Bạn quyết**: Duyệt bao bì, hoặc nói chỗ chưa được
- **Cửa duyệt**: bao bì (`packaging`)
- **Repo lo việc này**: design-os-brand

## Bàn giao

### 11. Ảnh món hàng và người lạ

**Bạn nói**

```text
Dựng ảnh từ chính file in: một mặt bàn, nắng sáng, cả bộ chung một kiểu sáng. Rồi làm mờ hết chữ và hỏi bốn người bên trong là gì. Dưới ba người đoán đúng, hoặc có người nói thuốc, mồi hay đồ cho thú, thì tìm nguyên nhân rồi làm lại.
```

- **AI làm**: Trong thư mục công cụ: `python studio/export.py BRAND SCENE.json OUT`, rồi Blender với `studio/stage.py`. Luật nằm ở mục L15 trong look.md.
- **Bạn nhận**: Ảnh trong `stage/`
- **Xong khi**: Ba trong bốn người lạ đoán đúng loại hàng ngay lần đầu. Chú thích ghi rõ là ảnh dựng trên máy.
- **Bạn quyết**: Ảnh nào được đăng
- **Repo lo việc này**: design-os-brand

### 12. File cho xưởng in

**Bạn nói**

```text
Xuất file in nháp để xưởng xem trước. Chỉ xuất bản chính sau khi tôi duyệt bao bì. Kèm một trang cho xưởng: mực, giấy, cỡ, chỗ dán, và điều họ phải xác nhận.
```

- **AI làm**: Chạy `design-os-brand -C BRAND print --draft`, rồi `design-os-brand -C BRAND look --out FOLDER`. Duyệt xong thì `design-os-brand -C BRAND print`. Trong thư mục mã nguồn, `python3 studio/pack.py BRAND OUT` gom tất cả vào một thư mục và viết luôn trang cho xưởng. Lệnh này cần tờ tổng quan ở bước 14 trước.
- **Bạn nhận**: Mỗi món một PDF trong `print/`
- **Xong khi**: L1 đến L5 đạt. Việc kế tiếp là bản in thử của xưởng và một mẫu cắt từ giấy thật.
- **Bạn quyết**: Khi nào gửi xưởng
- **Repo lo việc này**: design-os-brand

### 13. Màn hình và màu cho web

**Bạn nói**

```text
Làm ảnh đại diện, ảnh bìa và ba bài đăng từ cùng bản vẽ với bao bì. Rồi xuất màu và chữ thành file cho web.
```

- **AI làm**: Chạy `design-os-brand -C BRAND tokens`, rồi `npx ease-design tokens compile BRAND/tokens/brand.tokens.json --target css`, lệnh này cần Node. Dùng các tên kết thúc bằng `-hex`. Không có Node thì chép tay các giá trị đó từ file token và nói rõ là chép tay.
- **Bạn nhận**: `screen/`, `tokens/brand.tokens.json`
- **Xong khi**: Phép kiểm `tokens` đạt, và ảnh đại diện vẫn đọc được ở cỡ 40 điểm ảnh.
- **Bạn quyết**: Đăng gì, ở đâu
- **Repo lo việc này**: design-os-brand, design-os

### 14. Tờ tổng quan, sổ, thư mục bàn giao

**Bạn nói**

```text
Gom cả thương hiệu lên một tờ, làm sổ thương hiệu, và gói mọi thứ xưởng in, thợ và tôi cần vào một thư mục. Trang đầu thư mục ghi rõ cái gì còn nháp, cái gì chờ tôi, cái gì chưa ai thử.
```

- **AI làm**: Viết `BRAND/board/board.json`; `python studio/board.py --help` và `python studio/book.py --help` liệt kê các mục cần có. Chưa có ảnh studio thì bỏ `scene`, tờ tổng quan sẽ vẽ các món. Trong thư mục công cụ: `python studio/board.py BRAND`, `python studio/book.py BRAND book.pdf`, `python studio/pack.py BRAND OUT PICTURES`. Rồi `design-os-brand -C BRAND validate`.
- **Bạn nhận**: Một tờ, một cuốn sổ, một thư mục có mã kiểm
- **Xong khi**: `validate` in ra `ok`, và trang đầu có danh sách cửa duyệt còn chờ.
- **Bạn quyết**: Cho phát hành
- **Cửa duyệt**: phát hành (`release`)
- **Repo lo việc này**: design-os-brand

## Sửa

### 15. Sửa về sau

**Bạn nói**

```text
Đổi [cái gì] thành [cái gì] vì [lý do]. Trước hết nói tôi biết việc này mở lại phần duyệt nào. Rồi sửa từ nguồn, dựng lại mọi thứ đi theo, và cho tôi xem trước với sau.
```

- **AI làm**: Sửa hồ sơ, bố cục hoặc bản vẽ, không sửa file kết quả. [Bảng trường](../skills/es-brand-identity/contract.md) ghi phần nào của hồ sơ mở lại cửa duyệt nào, và `design-os-brand -C BRAND status` gọi tên chúng sau khi sửa. Chạy `design-os-brand -C BRAND rebuild`: dựng lại mọi thứ đi theo, dừng ở lỗi đầu tiên. Đổi cỡ hộp thì phải dời vị trí trong bố cục và nới hình trước. Rồi `design-os-brand -C BRAND validate`.
- **Bạn nhận**: Vẫn các file đó, dựng lại
- **Xong khi**: `validate` in ra `ok`, không còn ảnh hay phiếu thử cũ.
- **Bạn quyết**: Duyệt lại phần đã đổi
- **Repo lo việc này**: design-os-brand

## Ra khỏi chiếc hộp

Bước 1 tới 15 cho ra một thương hiệu đem in được. Chỉ cần bao bì thì dừng ở đó. Bước 16 tới 23 làm theo thứ tự nào cũng được, miễn là logo và màu đã duyệt. Bước 18 ghi thêm vào `rules`, nên lượt duyệt phát hành phải xem lại. Bước 24 làm sau cùng.

### 16. Cách viết

**Bạn nói**

```text
Đọc năm thứ tôi từng viết: [đường dẫn hoặc đoạn chữ]. Nói lại cách tôi nói chuyện bằng bốn câu ngắn. Rồi viết tám cặp: một câu mình sẽ không bao giờ đăng, và câu mình sẽ đăng. Chỉ dùng điều có trong hồ sơ. Thiếu số nào thì để ô trống có tên.
```

- **AI làm**: Ghi phần `voice` vào hồ sơ: `manner`, ít nhất ba `pairs`, và đúng từng chữ không dùng trong `never`. Điều đáng khoe nhất mà có thật thì nói trước, kèm con số. Phép kiểm `kit` tìm các chữ không dùng đó trên mọi trang, mọi danh sách và mọi bao bì.
- **Bạn nhận**: `voice` trong `brand.json`
- **Xong khi**: Chủ thương hiệu đọc to từng câu và thấy mình sẽ nói với bạn bè y như vậy. Không câu nào dựa vào điều chưa ai biết.
- **Bạn quyết**: Câu nào đúng giọng của mình
- **Repo lo việc này**: design-os-brand, design-os-vietnamese

### 17. Họa tiết và hình vẽ có việc

**Bạn nói**

```text
Cho tôi xem bảy họa tiết và hình vẽ cho thương hiệu này. Mỗi cái làm được việc gì, nói rõ. Chỉ để trang trí thì bỏ. Đặt lên món thật, đừng đặt trên ô vuông phẳng. Tôi giữ nhiều nhất ba cái.
```

- **AI làm**: Cho người đi tìm họa tiết và bề mặt trước, như `concepts.md` chỉ. Vẽ mỗi họa tiết thành một ô lặp bằng SVG, phần nào tràn mép này thì vẽ lại ở mép kia. Cái nào được giữ thì ghi vào `drawings` kèm `job` của nó. Rồi chạy `design-os-brand -C BRAND kit`, lệnh này đo chỗ hai ô không khớp nhau. Nó không biết hình có thật sự nằm trên món mà `used_on` kể hay không, nên phải nhìn.
- **Bạn nhận**: `drawings` trong `brand.json`, mỗi họa tiết một ô SVG
- **Xong khi**: Cái nào cũng gọi được tên bằng việc nó làm, ví dụ một cây thước đo được thật. Không có hai cái làm cùng một việc.
- **Bạn quyết**: Giữ cái nào
- **Repo lo việc này**: design-os-brand

### 18. Chữ riêng, khi thật cần

**Bạn nói**

```text
Mình có thật sự cần bộ chữ riêng không? Chỉ cho tôi thấy chỗ font có sẵn không làm được. Nếu có, viết mục tiêu bằng một câu trước. Rồi cho ba hướng đặt cạnh bao bì thật. Vẽ chữ tiếng Việt trước.
```

- **AI làm**: Phần lớn thương hiệu dừng ở đây, và như vậy là tốt: ghi lý do vào `rules`. Nếu làm thì ghi mục tiêu vào `rules` trước khi vẽ chữ đầu tiên. Vẽ Ẫ, Ữ, Ợ và Ằ trước bảng chữ cái. Mỗi phép thử phải có một lỗi gài sẵn, để biết nó có báo lỗi thật. Rồi chạy `design-os-brand -C BRAND type`.
- **Bạn nhận**: Một lý do để không làm, hoặc một file font kèm mục tiêu
- **Xong khi**: Mục tiêu là một luật do chủ thương hiệu quyết, và phép thử nào cũng đã cố ý cho hỏng một lần.
- **Bạn quyết**: Có vẽ chữ không, và để làm gì
- **Repo lo việc này**: design-os-brand

### 19. Ảnh người

**Bạn nói**

```text
Đây là ảnh của [người], đã đồng ý cho dùng vào [việc]. Cho tôi xem chín cách dùng trên cùng một tờ. Giữ nền thật của ảnh. Cho chữ đứng sau lưng người. Đừng đụng vào mặt. Ảnh nào do AI làm hoặc sửa thì ghi rõ bên cạnh.
```

- **AI làm**: Thương hiệu không có ảnh người thì không ghi gì, đi tiếp. Có thì ghi ảnh được giữ vào `pictures`: ảnh làm bằng cách nào ở `made`, ai đồng ý và cho dùng vào việc gì ở `allowed_by`. Ảnh do AI làm phải có `label`, và phép kiểm `kit` tìm đúng dòng chữ đó trên mỗi trang có ảnh. Ảnh ở lại trên máy này cho tới khi chủ ảnh cho phép gửi tới một dịch vụ, gọi đúng tên.
- **Bạn nhận**: Một tờ các kiểu ảnh, `pictures` trong `brand.json`
- **Xong khi**: Người trong ảnh đã xem, và người quen của họ không thấy mặt bị đổi.
- **Bạn quyết**: Giữ kiểu nào, và ảnh được gửi đi đâu
- **Repo lo việc này**: design-os-brand

### 20. Quần áo và đồ dùng

**Bạn nói**

```text
Làm những món mà không có tên mình người ta vẫn muốn dùng. Bắt đầu từ cách họ sống: [họ làm gì cả ngày]. Cho tôi xem ba cái áo và năm món đồ. Món nào cũng có một ý sinh ra từ lúc dùng nó. Đừng làm áo sự kiện.
```

- **AI làm**: Cho người đi tìm về lối sống, kiểu dáng và món đồ, như `concepts.md` chỉ. Hỏi xưởng cách in, nét nhỏ nhất và vùng in trước khi vẽ. Ghi từng món vào `goods` với cỡ, cách in và công dụng, rồi chạy `goods`. `studio/export.py` và `studio/stage.py` dựng ảnh từ đúng file in đó. `python scripts/gallery.py BRAND SCENE.json PICTURE.png` cất ảnh cạnh cảnh dựng, nhờ vậy `kit` biết khi nào ảnh đã cũ. `studio/lines.py` đổi file 3D thành hình nét để in. Cho xem mặt trước và mặt sau trên đúng dáng áo, đừng đặt trên ô phẳng. Không đặt làm món nào khi chủ thương hiệu chưa gật.
- **Bạn nhận**: Ảnh từng món, và bản vẽ in đúng cỡ thật
- **Xong khi**: Người lạ nói được ai sẽ mặc và mặc lúc nào mà không cần đọc tên.
- **Bạn quyết**: Làm món nào, làm bao nhiêu
- **Repo lo việc này**: design-os-brand

## Ra mắt

### 21. Bộ ảnh ra mắt từ một bảng

**Bạn nói**

```text
Mình ra mắt [sản phẩm] ngày [ngày]. Gom mọi tấm ảnh cần cho [các kênh] vào một bảng: kênh, cỡ, chữ, trong ảnh có gì. Làm tất cả từ bảng đó. Khi tôi đổi một chữ thì sửa bảng rồi làm lại.
```

- **AI làm**: Ghi bảng vào `launch/launch.json` và khai nó ở `launch`. Lấy cỡ ảnh theo tên trong `design-os-brand limits picture`. Kênh nào chưa có thì ghi số điểm ảnh kèm trang trợ giúp đã đọc. Không có trang nào thì ghi ở `from` là tự chọn cỡ, phép kiểm sẽ báo chưa ai xác nhận. Ảnh chụp nào cũng khai ở `pictures` trước. Rồi chạy `python studio/launch.py BRAND` và `design-os-brand -C BRAND launch`, thêm `python studio/launch.py BRAND --templates OUT` để có khuôn mẫu còn sửa được chữ. Ảnh tối thì dùng `mark_form`. Khung đứng và khung ngang thì dựng ảnh mới cho đúng khung, cất bằng `scripts/gallery.py`. Họa tiết trong `drawings` tự lặp cho đầy khung. Không ai sửa tay một tấm đã xong.
- **Bạn nhận**: `launch/launch.json`, mỗi dòng một tấm ảnh, và khuôn mẫu còn sửa được chữ
- **Xong khi**: Ảnh nào cũng đúng cỡ của kênh, không chữ nào nằm dưới nút của ứng dụng, và đọc được chữ trên điện thoại.
- **Bạn quyết**: Câu chữ, và cho xem gì trước
- **Repo lo việc này**: design-os-brand, design-os-vietnamese

### 22. Lịch đăng bài

**Bạn nói**

```text
Lên lịch đăng cho bốn tuần quanh ngày ra mắt. Mỗi bài ghi ngày, kênh, câu chữ, tấm ảnh, và điều gì phải đúng rồi mới được đăng. Không bài nào tự đăng khi chưa có tôi.
```

- **AI làm**: Thêm `posts` vào cùng bảng đó. Đếm ngày từ ngày ra mắt, để khi trễ thì cả lịch dời theo. Điều kiện ghi ở `needs` phải là chuyện kiểm được, ví dụ đã cầm mẫu in trên tay. Con số nào cũng ghi vào `facts` kèm nguồn. Giá hay kết quả chưa ai biết thì để ô trống có tên. `python studio/calendar_page.py BRAND OUT.html` làm ra trang để chép và đăng. Đừng tự điền `met`: người thật nói điều kiện nào đã xong, ngày nào, bằng lời của họ. Việc đó không làm lượt duyệt ra mắt phải làm lại.
- **Bạn nhận**: Một lịch, có sẵn chữ của từng bài
- **Xong khi**: Bài nào cũng có điều kiện, và không bài nào kể chuyện chưa xảy ra.
- **Bạn quyết**: Ngày ra mắt, và ai là người đăng
- **Repo lo việc này**: design-os-brand, design-os-vietnamese

### 23. Một cách chuyển động

**Bạn nói**

```text
Cho thương hiệu một cách chuyển động, lấy từ chính logo. Nói rõ cái gì động, trong bao lâu, và cái gì không bao giờ động. Làm thêm bản cho người đã tắt chuyển động.
```

- **AI làm**: Ghi cách chuyển động, hai mức thời lượng và thứ không bao giờ động vào `motion`. Ghi từng bước của logo vào bảng mà `motion.mark` chỉ tới; `python studio/motion.py --help` kể các trường của bảng, `python studio/motion.py BRAND` làm ra file SVG và phim, rồi `motion` kiểm. Đổi nhỏ thì nhanh, đổi lớn thì chậm hơn. Chuyển động cho thấy vật từ đâu tới hoặc cái gì vừa đổi, không có lý do đó thì đứng yên. Không chớp nháy, không che chữ khi người ta đang đọc.
- **Bạn nhận**: Một luật chuyển động, và một phim ngắn của logo
- **Xong khi**: Người xem thấy hai lần là nhận ra cách động đó trên món khác, và tắt chuyển động đi trang vẫn nói đủ.
- **Bạn quyết**: Cách chuyển động
- **Repo lo việc này**: design-os-brand

### 24. Trang và phim, món nào cũng có chỗ

**Bạn nói**

```text
Làm một trang và một phim khoảng một phút, cho thấy mọi thứ mình đã làm. Phần sau nối phần trước bằng nhưng hoặc vì vậy. Đầu trang có một câu và một nút. Rồi chứng minh món nào trong bộ cũng có chỗ.
```

- **AI làm**: Viết trang thành một bảng, `page/page.json`: mỗi đoạn nói một điều, cho thấy điều đó, và nối đoạn trước bằng nhưng hoặc vì vậy. `python studio/site.py BRAND` dựng trang và tự đánh dấu hình nào cho thấy món nào. Viết phim trong `film/film.json` rồi chạy `python studio/film.py BRAND`. Đưa cho nó ảnh chưa có chữ, vì ảnh ra mắt đã xong sẽ bị cắt mất chữ ở mép. Khai cả hai trong `places`. Chạy `design-os-brand -C BRAND kit`, lệnh này kể ra món nào chưa ai thấy. Mở trang ở bề ngang 375, 768 và 1440 điểm ảnh, rồi xem phim tới hết. Xong thì dừng. Bấm đăng là việc của chủ thương hiệu.
- **Bạn nhận**: Một trang, một phim, `places` trong `brand.json`
- **Xong khi**: Phép kiểm `kit` đạt, và món nào bỏ ra ngoài cũng có lý do.
- **Bạn quyết**: Cho ra mắt
- **Cửa duyệt**: ra mắt (`launch`)
- **Repo lo việc này**: design-os-brand

## Khi kết quả chưa đúng ý

**Hình bị đọc ra thứ xấu**

```text
Nhìn giống [thứ tôi không muốn]. Bỏ ý này, làm ý khác. Đừng chỉnh màu hay tỉ lệ.
```

**Màu nhìn không hợp**

```text
Màu này lạc. Trong bức ảnh gốc nó nằm ở đâu? Không có thì bỏ, và cho tôi xem hai họa tiết trong họ màu đang có.
```

**Bao bì nhìn như mọi bao bì khác**

```text
Chưa đủ sáng tạo. Đi tìm ba thứ có thật trước, kèm đường dẫn. Nói mỗi cái hay ở đâu. Rồi mới vẽ lại.
```

**Chỉ một chỗ sai, còn lại tốt**

```text
Giữ nguyên phần tôi đã duyệt. Chỉ sửa [chỗ này]. Cho tôi xem khác nhau chỗ nào.
```

**Muốn nhanh, không muốn bị hỏi**

```text
Làm tiếp, đừng hỏi. Chỉ dừng khi cần tôi duyệt, khi tốn tiền, hoặc khi có gì gửi ra khỏi máy này. Ghi lại từng chỗ bạn chọn giúp tôi.
```

**Ảnh người bị cắt nền xấu**

```text
Ảnh cắt nền nhìn rẻ tiền. Trả lại nền thật, cho chữ đứng sau lưng người. Cho tôi xem nhiều kiểu trên cùng một tờ.
```

**Áo nhìn như áo sự kiện**

```text
Không ai mặc cái này lần thứ hai. Quên logo đi. Kể tôi nghe người mặc nó sống thế nào trước, rồi mới vẽ thứ hợp với cuộc sống đó.
```

**Biểu đồ nhìn như bị lỗi**

```text
Nhìn như thiếu mất cái gì. Mỗi ký hiệu phải tự nói được giá trị của nó. Che dòng chú thích đi rồi xem tôi còn đọc được không.
```

**Phần mở đầu rối**

```text
Đầu trang nhiều chữ quá. Giữ một câu và một nút. Phần còn lại đưa xuống dưới, hoặc bỏ.
```

**Có món làm ra mà không ai thấy**

```text
[Món này] nằm ở đâu? Liệt kê từng món trong bộ và chỗ của nó. Món nào chưa có chỗ thì cho nó một chỗ, hoặc nói tôi nghe mình làm ra để làm gì.
```

## Repo DESIGN:OS nào lo khâu nào

**Đang dùng trong bộ này**

| Repo | Việc nó làm ở đây | Bước |
| --- | --- | --- |
| [design-os-brand](https://github.com/jangtrinh/design-os-brand) | Hồ sơ, phép kiểm, phiếu thử, file in, ảnh và sổ | 1-24 |
| [design-os-origami](https://github.com/jangtrinh/design-os-origami) | Vẽ khuôn bế hộp giấy theo milimét | 1, 7, 8 |
| [design-os-knowledge-builder](https://github.com/jangtrinh/design-os-knowledge-builder) | Làm ra mười bốn tài liệu hướng dẫn, ghi nguồn cạnh từng ý. Chỉ cần khi thêm thị trường hay chất liệu mới | 3, 5, 6, 8, 9 |
| [design-os-vietnamese](https://github.com/jangtrinh/design-os-vietnamese) | Soát tiếng Việt trên bao bì | 9, 16, 21, 22 |
| [design-os](https://github.com/jangtrinh/design-os) | Đổi màu thương hiệu thành CSS cho web | 13 |

**Có thể đi tiếp, chưa thử với bộ này**

| Repo | Việc nó làm ở đây | Bước |
| --- | --- | --- |
| [design-os-figma-plugin](https://github.com/jangtrinh/design-os-figma-plugin) | Cho AI đưa logo và màu vào file Figma đang mở | 13 |
| [design-os-studio](https://github.com/jangtrinh/design-os-studio) | Vẽ màn hình cho thương hiệu, không cần Figma | 13 |
| [design-os-svg-animation](https://github.com/jangtrinh/design-os-svg-animation) | Làm logo chuyển động | 13 |
| [design-os-github-page](https://github.com/jangtrinh/design-os-github-page) | Dựng trang GitHub cho dự án | 14 |
