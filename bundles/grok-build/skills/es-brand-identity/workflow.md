<!-- Made by scripts/skill_files.py from docs/workflow.json. Do not edit. -->
# From a brief to a launch, step by step

A person says the words in the grey boxes, in either language. Fill in the square brackets. Do one step, show the result, say what comes next.
Skip a step only when its result is already there. Stop at each approval: only the owner opens it, in their own words.
BRAND is the folder of the brand. The `studio/` commands and `examples/` need a checkout of design-os-brand.

To run all of it:

```text
Use es-brand-identity and follow workflow.md from step 1. After each step, show me the result and say what comes next. Stop at each approval.
```

```text
Dùng es-brand-identity, đi theo workflow.md từ bước 1. Xong mỗi bước thì cho tôi xem kết quả và nói bước kế là gì. Dừng ở mỗi chỗ cần tôi duyệt.
```

## Understand

### 1. Set up

**Say this**

```text
Cài design-os-brand và design-os-origami từ github.com/jangtrinh, cùng skill es-brand-identity cho AI tôi đang dùng. Chạy kiểm ví dụ Lưng Đèo. Rồi báo tôi cái gì chạy được, cái gì máy này còn thiếu. Muốn cài thêm chương trình khác thì hỏi tôi trước.
```

```text
Install design-os-brand and design-os-origami from github.com/jangtrinh, and the es-brand-identity skill for the agent I am using. Check the Lưng Đèo example. Then tell me what works and what is still missing on this machine. Ask before you install any other program.
```

- **The agent**: Follow Install in the README. Run `design-os-brand -C examples/lung-deo validate`, then `design-os-brand profiles`.
- **You get**: A tool that runs
- **Done when**: `validate` prints `ok`. Missing programs are named: librsvg, Poppler, Blender, a press profile, and Node for step 13.
- **You decide**: What may be installed
- **Helped by**: design-os-brand, design-os-origami

### 2. The brief

**Say this**

```text
Dùng es-brand-identity, đi theo workflow.md từ bước 2. Tôi muốn làm thương hiệu cho [món gì], tên [tên, hoặc chưa có]. Bán cho [ai], ở [đâu], giá khoảng [bao nhiêu]. Điều khác biệt có thật: [một điều]. Hỏi tôi tối đa năm câu còn thiếu, mỗi câu kèm vài lựa chọn. Cái gì tôi chưa biết thì ghi là chưa biết, đừng bịa.
```

```text
Use es-brand-identity and follow workflow.md from step 2. I want a brand for [what], called [name, or no name yet]. It sells to [who], in [where], for about [price]. What is truly different: [one fact]. Ask me at most five questions about what is missing, each with a few choices. Write down what I do not know yet as unknown. Do not make it up.
```

- **The agent**: Run `design-os-brand -C BRAND init`, write `foundation` into the record, and list what nobody knows yet under `unknown`. If they have a mark already, write it into `today` with what to keep and what to leave. [The contract](contract.md) has every field. A field that must be filled and has no answer yet gets a blank such as [CHARACTER], and the gate waits for it. Then run `design-os-brand -C BRAND status`.
- **You get**: `brand.json`: audience, promise, proof, character, what it refuses
- **Done when**: Each proof is a fact that can be checked, and `status` names the next step.
- **You decide**: Is this my brand, in my words?
- **Approval**: `foundation`
- **Helped by**: design-os-brand

### 3. The shelf and the name

**Say this**

```text
Trước khi vẽ, cử hai người đi tìm hiểu riêng. Một người xem mười sản phẩm đứng cạnh món của tôi và nói chúng có chung thói quen gì. Một người soát tên [tên]: đọc lớn, bỏ dấu, đọc sai một dấu, và ai đang dùng rồi. Ý nào cũng kèm đường dẫn. Không tìm thấy thì nói không tìm thấy.
```

```text
Before you draw, send two workers out separately. One looks at ten products that stand beside mine and says which habit they share. One checks the name [name]: read aloud, read without its marks, read with one wrong mark, and who already uses it. Every finding has a link. If nothing was found, say so.
```

- **The agent**: Follow [concepts.md](concepts.md), parts 1 and 4, and [the guide on names](references/name-and-mark-screening.md).
- **You get**: Notes with links in `refs/`
- **Done when**: The bad readings of the name are listed, or it says that none was found. This is screening, not legal clearance.
- **You decide**: Keep the name, or change it
- **Helped by**: design-os-brand, design-os-knowledge-builder

### 4. Taste

**Say this**

```text
Đây là năm thứ tôi thích và hai thứ tôi ghét: [ảnh hoặc đường dẫn]. Với từng cái, hỏi tôi thích đúng điểm nào. Rồi viết gu của tôi thành ba đến năm câu mà người khác có thể cãi lại, và đọc lại cho tôi sửa.
```

```text
Here are five things I like and two I dislike: [pictures or links]. For each one, ask me what exactly I like. Then write my taste in three to five sentences that somebody could disagree with, and read them back to me.
```

- **The agent**: Write `taste` into the record: `heroes` with the reason for each, one `lane`, and the `vetoes`. Each hero is a picture in `refs/`, so find one for anything the owner only described. Keep the sentences in `refs/taste.md`.
- **You get**: `taste` in `brand.json`
- **Done when**: Each reason names something you can see. The words modern and premium are not reasons.
- **You decide**: Is this my taste?
- **Approval**: `taste`
- **Helped by**: design-os-brand

## Identity

### 5. The mark

**Say this**

```text
Cho tôi ba ý logo khác hẳn nhau, vẽ một màu, chưa cần trau chuốt. Đưa từng cái cho hai người không biết gì xem: không tên, không câu chuyện, xem thẳng, lật, ngược, xoay và thu nhỏ. Có một người thấy thô tục hay xui là bỏ luôn ý đó, đừng chỉnh. Cho tôi xem các ý còn lại cạnh nhau, kèm lời người lạ nói.
```

```text
Give me three ideas for the mark that differ in kind, in one ink, not refined yet. Show each one to two people who know nothing: no name, no story, upright, mirrored, upside down, turned and small. If one person sees something crude or unlucky, drop the idea and do not repair it. Show me the ones that are left, side by side, with what the strangers said.
```

- **The agent**: Write into `surfaces` what will be printed: `id`, `object`, `material`, `process`, `mark_width_mm`. The dieline can wait. A stamp or a sign that carries only the mark gets `only_mark` with the reason, and no check waits for its artwork. Draw each idea as SVG shapes, or start from letters with `design-os-brand -C BRAND outline`. Run `design-os-brand -C BRAND look --idea FILE --idea FILE --out FOLDER`: `ideas-look.png` shows them together, and each stranger gets one picture whose name ends in `-strangers.png`. Fill in `mark` with the chosen one, then run `design-os-brand -C BRAND mark`.
- **You get**: `mark/master.svg`, `checks/mark.svg`, `ideas-look.png`
- **Done when**: `mark` passes at the printed width, and no stranger read it as something crude.
- **You decide**: Which mark
- **Approval**: `mark`
- **Helped by**: design-os-brand, design-os-knowledge-builder

### 6. Colour and letters

**Say this**

```text
Lấy màu từ một bức ảnh: [một nơi, món hàng, một chất liệu]. Không thêm màu ngoài họ đó, trừ khi người lạ nhìn là hiểu vì sao. Chọn hai phông vẽ đẹp các chữ ẫ ữ ợ Ằ và tôi được phép dùng để in. Cho tôi xem từng màu trên màn hình cạnh màu đó sau khi in.
```

```text
Take the colours from one picture: [a place, the product, a material]. No colour from outside that family unless a stranger can see why. Choose two typefaces that draw ẫ ữ ợ Ằ well and that I may use in print. Show me each colour on the screen beside the same colour after printing.
```

- **The agent**: Fill in `colours`, `pairs` and `type`, and `press` for each surface from `design-os-brand profiles`. Run `design-os-brand -C BRAND colour` and `design-os-brand -C BRAND type`. Then show `colours-look.png` from `design-os-brand -C BRAND look --out FOLDER`.
- **You get**: `colours`, `pairs`, `type`; the fonts with their licences; `colours-look.png`
- **Done when**: Both checks pass, or a colour the press cannot mix got its own spot ink.
- **You decide**: The colours, the letters, and how many inks to pay for
- **Approval**: `system`
- **Helped by**: design-os-brand, design-os-knowledge-builder

## The pack

### 7. The form of the pack

**Say this**

```text
Khoan vẽ hộp. Cử hai người đi tìm: một người tìm dạng, mở ra sao, thấy gì trước, dùng xong thành cái gì. Một người tìm họa tiết. Ví dụ có thật, kèm đường dẫn. Rồi cho tôi ba phương án trên bao bì đã gấp, đặt cạnh nhau, mỗi cái trả lời bốn câu trong concepts.md. Hộp chữ nhật có dải màu thì không tính.
```

```text
Do not draw a box yet. Send two workers out: one for the form, how it opens, what I see first, what it becomes when it is empty. One for the pattern. Real examples, with links. Then show me three options on the folded pack, side by side, each with the four answers from concepts.md. A plain box with a colour band does not count.
```

- **The agent**: Follow [concepts.md](concepts.md), parts 1 and 2. Write each option into `surfaces` under its own `id` and draw it as in step 8, roughly. Then `design-os-brand -C BRAND compose` and `design-os-brand -C BRAND look --out FOLDER`: `packs-look.png` shows the folded options side by side at one scale. Take out the ones that are dropped.
- **You get**: Three folded options on one picture
- **Done when**: The options differ in how they open, not only in colour.
- **You decide**: Which one, or all of them
- **Helped by**: design-os-brand, design-os-origami

### 8. Dieline and artwork

**Say this**

```text
Làm phương án [số]. Bên trong đựng [khối lượng hoặc cỡ], in ở [xưởng, kiểu in, loại giấy]. Vẽ khuôn bế và gấp thử từng bước trên máy trước. Rồi mới đặt logo, chữ và họa tiết. Nếu hai tờ giấy đâm vào nhau hay lộ mặt trắng thì sửa khuôn, đừng che bằng hình.
```

```text
Make option [number]. It holds [weight or size], printed by [printer, process, board]. Draw the dieline and fold it step by step on the computer first. Then place the mark, the words and the pattern. If two sheets run through each other or a white side shows, correct the dieline. Do not hide it in the picture.
```

- **The agent**: Run `design-os-brand -C BRAND box`: it lists every panel with its size. Or draw the form by hand with the style `drawn` and its `poses`. Write `layout.json` with positions in mm from the top left corner of a panel. Then `design-os-brand -C BRAND compose` and `design-os-brand -C BRAND check`.
- **You get**: `dieline.svg`, `layout.json`, `artwork.svg` for each pack
- **Done when**: `artwork` has no finding: bleed, folds, glue, smallest text, room round the mark. Somebody looked at every face of the folded pack, because the tool does not know which way is up.
- **You decide**: The printer, the board and the size
- **Helped by**: design-os-brand, design-os-origami, design-os-knowledge-builder

### 9. Label and words

**Say this**

```text
Viết chữ trên bao bì theo cách người mình nói thật. Đủ các mục luật nhãn Việt Nam đòi cho [loại hàng]. Cái gì tôi chưa đưa, như địa chỉ, số công bố, hạn dùng, thì chừa ô trống có tên. Đừng điền số nghe hợp lý. Soát tiếng Việt xong thì đưa tôi toàn bộ câu chữ trên một trang để đọc.
```

```text
Write the words on the pack the way people here really speak. Show everything the Vietnamese label rules ask for [kind of goods]. If I have not given you something, such as the address, the declaration number or the shelf life, leave a named blank. Do not fill in a likely value. Check the Vietnamese, then give me the words on one page to read.
```

- **The agent**: Follow [the guide on food labels](references/vietnam-food-label.md) and fill in `label`. Another amount on the pack, such as one serving, goes into `other_amounts`; any amount that is not named there is a fault. From a checkout of design-os-vietnamese, run `python3 skills/vietnamese-ecommerce-retail/scripts/validate_copy.py --domain ecommerce WORDS.md`.
- **You get**: The words on one page, and the `label` part of the record
- **Done when**: No `label-missing` line is left. Each blank has a name in square brackets, `design-os-brand -C BRAND validate` lists it, and the final print file waits for it. Another country needs its own research first.
- **You decide**: Is every word true?
- **Helped by**: design-os-brand, design-os-vietnamese, design-os-knowledge-builder

### 10. Proof and approval

**Say this**

```text
Cho tôi xem phiếu thử của từng món, kèm ba con số sát giới hạn nhất. Nói thẳng cái gì chưa ai thử. Đừng duyệt giùm tôi.
```

```text
Show me the proof sheet of each pack, with the three numbers that come closest to their limit. Say plainly what nobody has tested yet. Do not approve anything for me.
```

- **The agent**: Run `design-os-brand -C BRAND proof`, then `design-os-brand -C BRAND status`. When the owner answers, record the answer word for word with `design-os-brand -C BRAND approve`.
- **You get**: A sheet for each pack in `proof/`
- **Done when**: The owner said yes in their own words, or the gate still waits. A changed file opens the gate again.
- **You decide**: Approve the pack, or say what is wrong
- **Approval**: `packaging`
- **Helped by**: design-os-brand

## Hand over

### 11. Pictures and strangers

**Say this**

```text
Dựng ảnh từ chính file in: một mặt bàn, nắng sáng, cả bộ chung một kiểu sáng. Rồi làm mờ hết chữ và hỏi bốn người bên trong là gì. Dưới ba người đoán đúng, hoặc có người nói thuốc, mồi hay đồ cho thú, thì tìm nguyên nhân rồi làm lại.
```

```text
Make the pictures from the print files themselves: one table, morning light, the same light for the whole range. Then blur every word and ask four people what is inside. If fewer than three get it right, or one of them says medicine, bait or pet food, find the cause and make it again.
```

- **The agent**: From the checkout: `python studio/export.py BRAND SCENE.json OUT`, then Blender with `studio/stage.py`. The rule is L15 in [look.md](look.md).
- **You get**: Pictures in `stage/`
- **Done when**: Three of four strangers name the right kind of goods first. The caption says it is a computer picture.
- **You decide**: Which pictures may go out
- **Helped by**: design-os-brand

### 12. The file for the printer

**Say this**

```text
Xuất file in nháp để xưởng xem trước. Chỉ xuất bản chính sau khi tôi duyệt bao bì. Kèm một trang cho xưởng: mực, giấy, cỡ, chỗ dán, và điều họ phải xác nhận.
```

```text
Make a draft print file so the printer can look at it. Make the final one only after I approve the pack. Add one page for the printer: inks, board, size, where to glue, and what they must confirm.
```

- **The agent**: Run `design-os-brand -C BRAND print --draft`, then `design-os-brand -C BRAND look --out FOLDER`. After the approval, `design-os-brand -C BRAND print`. In a checkout, `python3 studio/pack.py BRAND OUT` puts them in one folder with everything else and writes the page for the printer. It needs the page and the book of step 14 first.
- **You get**: A PDF for each pack in `print/`
- **Done when**: L1 to L5 pass. The printer's own proof and one sample cut from the real board come next.
- **You decide**: When it goes to the printer
- **Helped by**: design-os-brand

### 13. Screens and web colours

**Say this**

```text
Làm ảnh đại diện, ảnh bìa và ba bài đăng từ cùng bản vẽ với bao bì. Rồi xuất màu và chữ thành file cho web.
```

```text
Make an avatar, a cover and three posts from the same drawings as the pack. Then give me the colours and letters as a file for the website.
```

- **The agent**: Run `design-os-brand -C BRAND tokens`, then `npx ease-design tokens compile BRAND/tokens/brand.tokens.json --target css`, which needs Node. Use the names that end in `-hex`. Without Node, copy those values from the token file by hand and say so.
- **You get**: `screen/`, `tokens/brand.tokens.json`
- **Done when**: The `tokens` check passes, and the avatar is readable at 40 pixels.
- **You decide**: What to post, and where
- **Helped by**: design-os-brand, design-os

### 14. Page, book and folder

**Say this**

```text
Gom cả thương hiệu lên một tờ, làm sổ thương hiệu, và gói mọi thứ xưởng in, thợ và tôi cần vào một thư mục. Trang đầu thư mục ghi rõ cái gì còn nháp, cái gì chờ tôi, cái gì chưa ai thử.
```

```text
Put the whole brand on one page, make the brand book, and pack everything a printer, a maker and I need into one folder. The first page of the folder says what is still a draft, what waits for me, and what nobody has tested.
```

- **The agent**: Write `BRAND/board/board.json`; `python studio/board.py --help` and `python studio/book.py --help` list its keys. Without studio pictures leave `scene` out, and the page draws the packs. From the checkout: `python studio/board.py BRAND`, `python studio/book.py BRAND book.pdf`, `python studio/pack.py BRAND OUT PICTURES`. Then `design-os-brand -C BRAND validate`.
- **You get**: One page, one book, one folder with check sums
- **Done when**: `validate` prints `ok`, and the list of gates that still wait is on the first page.
- **You decide**: Release the brand
- **Approval**: `release`
- **Helped by**: design-os-brand

## Change

### 15. Changes

**Say this**

```text
Đổi [cái gì] thành [cái gì] vì [lý do]. Trước hết nói tôi biết việc này mở lại phần duyệt nào. Rồi sửa từ nguồn, dựng lại mọi thứ đi theo, và cho tôi xem trước với sau.
```

```text
Change [what] to [what] because [reason]. First tell me which approvals this opens again. Then change the source, make everything that follows from it again, and show me before and after.
```

- **The agent**: Change the record, the layout or the drawing, never the result. [The contract](contract.md) says which part of the record opens which approval again, and `design-os-brand -C BRAND status` names them after the change. Run `design-os-brand -C BRAND rebuild`: it makes everything that follows and stops at the first fault. After a new box size, move the positions in the layout and widen the pictures first. Then `design-os-brand -C BRAND validate`.
- **You get**: The same files, made again
- **Done when**: `validate` prints `ok`, and no old picture or proof is left.
- **You decide**: Approve again what has changed
- **Helped by**: design-os-brand

## Beyond the box

Steps 1 to 15 end with a brand that can be printed. A brand that only needs a pack stops there. Steps 16 to 23 can come in any order once the mark and the colours are approved. Step 18 writes into `rules`, so an approved release is shown to the owner again. Step 24 comes last.

### 16. How the brand writes

**Say this**

```text
Đọc năm thứ tôi từng viết: [đường dẫn hoặc đoạn chữ]. Nói lại cách tôi nói chuyện bằng bốn câu ngắn. Rồi viết tám cặp: một câu mình sẽ không bao giờ đăng, và câu mình sẽ đăng. Chỉ dùng điều có trong hồ sơ. Thiếu số nào thì để ô trống có tên.
```

```text
Read five things I wrote: [links or text]. Tell me how I talk, in four short lines. Then write eight pairs: a line we would never post, and the line we would. Use only facts from the record. Where a fact is missing, leave a named blank.
```

- **The agent**: Write `voice` into the record: `manner`, at least three `pairs`, and the exact words in `never`. Put the boldest true claim first, with its number. The `kit` check looks for the refused words on every page, in every list and on every pack.
- **You get**: `voice` in `brand.json`
- **Done when**: The owner reads the lines aloud and would say each one to a friend. No line needs a fact that nobody has.
- **You decide**: Which lines sound like us
- **Helped by**: design-os-brand, design-os-vietnamese

### 17. Patterns and drawings with a job

**Say this**

```text
Cho tôi xem bảy họa tiết và hình vẽ cho thương hiệu này. Mỗi cái làm được việc gì, nói rõ. Chỉ để trang trí thì bỏ. Đặt lên món thật, đừng đặt trên ô vuông phẳng. Tôi giữ nhiều nhất ba cái.
```

```text
Show me seven patterns and drawings for this brand. Say what work each one does. Leave out what only decorates. Put each on the real object, not on a flat square. I will keep three at most.
```

- **The agent**: Send workers out for pattern and surface first, as `concepts.md` says. Draw each pattern as one tile in SVG, and draw again at one edge what runs over the other. Write what the owner keeps into `drawings`, with its `job`. Then run `design-os-brand -C BRAND kit`: it measures where two tiles do not meet. It cannot see whether a drawing is really on the thing that `used_on` names, so look.
- **You get**: `drawings` in `brand.json`, one SVG tile for each pattern
- **Done when**: Each one is named by its work, such as a ruler you can measure with. No two do the same work.
- **You decide**: Which ones to keep
- **Helped by**: design-os-brand

### 18. Letters of its own, if it needs them

**Say this**

```text
Mình có thật sự cần bộ chữ riêng không? Chỉ cho tôi thấy chỗ font có sẵn không làm được. Nếu có, viết mục tiêu bằng một câu trước. Rồi cho ba hướng đặt cạnh bao bì thật. Vẽ chữ tiếng Việt trước.
```

```text
Do we need our own letters at all? Show me the place where a ready font fails us. If there is one, write the goal in one sentence first. Then show three directions beside our real pack. Draw the Vietnamese letters first.
```

- **The agent**: Most brands stop here, and that is a good answer: write the reason into `rules`. Otherwise write the goal into `rules` before the first letter. Draw Ẫ, Ữ, Ợ and Ằ before the alphabet. Plant one fault for each test, so that you know the test can fail. Then run `design-os-brand -C BRAND type`.
- **You get**: A reason not to, or a font file and its goal
- **Done when**: The goal is a rule that the owner decided, and each test has failed once on purpose.
- **You decide**: Whether to draw letters, and the goal
- **Helped by**: design-os-brand

### 19. Pictures of people

**Say this**

```text
Đây là ảnh của [người], đã đồng ý cho dùng vào [việc]. Cho tôi xem chín cách dùng trên cùng một tờ. Giữ nền thật của ảnh. Cho chữ đứng sau lưng người. Đừng đụng vào mặt. Ảnh nào do AI làm hoặc sửa thì ghi rõ bên cạnh.
```

```text
Here are photos of [person], who agreed to [use]. Show me nine ways to use them, on one sheet. Keep the real background. Let the letters stand behind the person. Do not touch the face. If AI made or changed a picture, say so beside it.
```

- **The agent**: No people in this brand? Write nothing and go on. Otherwise write what the owner keeps into `pictures`: how it was `made`, and in `allowed_by` who said yes to what. A picture made with AI needs a `label`, and the `kit` check looks for those words on each page that shows it. Photos stay on this machine until the owner allows one outside service by name.
- **You get**: One sheet of styles, `pictures` in `brand.json`
- **Done when**: The person has seen the pictures, and somebody who knows them finds no change in the face.
- **You decide**: Which styles to keep, and where a photo may be sent
- **Helped by**: design-os-brand

### 20. Clothes and things to use

**Say this**

```text
Làm những món mà không có tên mình người ta vẫn muốn dùng. Bắt đầu từ cách họ sống: [họ làm gì cả ngày]. Cho tôi xem ba cái áo và năm món đồ. Món nào cũng có một ý sinh ra từ lúc dùng nó. Đừng làm áo sự kiện.
```

```text
Make things people would use even without our name on them. Start from how they live: [what they do all day]. Show me three shirts and five objects. Each has one idea that comes from using it. No event shirts.
```

- **The agent**: Send workers out for the life, the cut and the object, as `concepts.md` says. Ask each maker for the process, the smallest line and the print area before you draw. Write each thing into `goods` with its size, its process and what people use it for, then run `goods`. `studio/export.py` and `studio/stage.py` render it from the same file. `python scripts/gallery.py BRAND SCENE.json PICTURE.png` keeps the picture beside its scene, so that `kit` can tell when it is old. `studio/lines.py` turns a model into a line drawing for a print. Show the front and the back on the real cut, never on a flat rectangle. Nothing is ordered without the owner.
- **You get**: Pictures of each object, and its artwork at real size
- **Done when**: A fresh viewer can say who would wear it and when, without reading the name.
- **You decide**: Which ones to make, and how many
- **Helped by**: design-os-brand

## Launch

### 21. Launch pictures from one table

**Say this**

```text
Mình ra mắt [sản phẩm] ngày [ngày]. Gom mọi tấm ảnh cần cho [các kênh] vào một bảng: kênh, cỡ, chữ, trong ảnh có gì. Làm tất cả từ bảng đó. Khi tôi đổi một chữ thì sửa bảng rồi làm lại.
```

```text
We launch [product] on [date]. Put every picture we need for [channels] in one table: channel, size, words, what it shows. Make them all from that table. When I change a word, change the table and make them again.
```

- **The agent**: Write the table as `launch/launch.json` and name it in `launch`. Take a size by its name from `design-os-brand limits picture`; for a channel that is not there, write the pixels and the help page you read. If there is no page, write in `from` that you chose the size yourself, and the check says it is not verified. Write each photo into `pictures` first. Then run `python studio/launch.py BRAND` and `design-os-brand -C BRAND launch`, and `python studio/launch.py BRAND --templates OUT` for files whose words can still be changed. On a dark photo use `mark_form`. Render a new photo for a tall or a wide shape, and keep it with `scripts/gallery.py`. A pattern from `drawings` fills its room with tiles. Nobody edits a finished picture by hand.
- **You get**: `launch/launch.json`, one picture for each row, and templates with live text
- **Done when**: Every picture has the exact size of its channel, no word stands under a button of the app, and the words can be read on a phone.
- **You decide**: The words, and what is shown first
- **Helped by**: design-os-brand, design-os-vietnamese

### 22. The calendar of posts

**Say this**

```text
Lên lịch đăng cho bốn tuần quanh ngày ra mắt. Mỗi bài ghi ngày, kênh, câu chữ, tấm ảnh, và điều gì phải đúng rồi mới được đăng. Không bài nào tự đăng khi chưa có tôi.
```

```text
Plan the posts for four weeks around the launch. For each one give the day, the channel, the words, the picture, and what must be true before it goes out. Nothing goes out without me.
```

- **The agent**: Add `posts` to the same table. Count days from the launch day, so that a delay moves the whole plan. Write each condition in `needs` as a fact somebody can check, such as a printed sample in hand. Write each number into `facts` with its source, and leave a named blank for a price or a result that nobody has. `python studio/calendar_page.py BRAND OUT.html` makes the page to post from. Never fill `met` yourself: a person says which needs are met, on which day, in their own words. That does not reopen the approval of the launch.
- **You get**: One calendar, with the text of every post
- **Done when**: Each post has a condition, and none claims something that has not happened.
- **You decide**: The launch day, and who posts
- **Helped by**: design-os-brand, design-os-vietnamese

### 23. One way to move

**Say this**

```text
Cho thương hiệu một cách chuyển động, lấy từ chính logo. Nói rõ cái gì động, trong bao lâu, và cái gì không bao giờ động. Làm thêm bản cho người đã tắt chuyển động.
```

```text
Give the brand one way to move, and take it from the mark. Say what moves, for how long, and what never moves. Make a version for people who have switched motion off.
```

- **The agent**: Write the move, its two times and what never moves into `motion`. Put the steps of the mark into the table that `motion.mark` names; `python studio/motion.py --help` lists its fields, and `python studio/motion.py BRAND` makes the SVG and the film. Then `motion` checks them. A small change is quick and a large one is slower. Movement shows where a thing comes from or what changed; without such a reason the thing stands still. Nothing flashes, and nothing hides words while they are being read.
- **You get**: One rule for motion, and a short film of the mark
- **Done when**: A viewer who sees the move twice recognises it on another object, and the page still says everything with motion off.
- **You decide**: The move
- **Helped by**: design-os-brand

### 24. A page and a film where everything has a place

**Say this**

```text
Làm một trang và một phim khoảng một phút, cho thấy mọi thứ mình đã làm. Phần sau nối phần trước bằng nhưng hoặc vì vậy. Đầu trang có một câu và một nút. Rồi chứng minh món nào trong bộ cũng có chỗ.
```

```text
Make one page, and a film of about a minute, that show everything we made. Each part follows the last one by but or therefore. The top has one sentence and one button. Then prove that every part of the kit has a place.
```

- **The agent**: Write the page as one table, `page/page.json`: each chapter says one thing, shows it, and follows by but or so. `python studio/site.py BRAND` makes the page and marks which part each picture shows. Write the film as `film/film.json`; `python studio/film.py BRAND` makes it. Give it photos without words; a finished launch picture loses the words at its edge. Name both in `places`. Run `design-os-brand -C BRAND kit`: it lists what nobody sees. Open the page at 375, 768 and 1440 pixels and play the film to the end. Then stop. Posting is the owner's own act.
- **You get**: One page, one film, `places` in `brand.json`
- **Done when**: The `kit` check passes, and each part that is left out has a reason.
- **You decide**: Show it to the world
- **Approval**: `launch`
- **Helped by**: design-os-brand

## When the result is not right

**A shape that reads badly**

```text
Nhìn giống [thứ tôi không muốn]. Bỏ ý này, làm ý khác. Đừng chỉnh màu hay tỉ lệ.
```

```text
It looks like [something I do not want]. Drop this idea and bring another one. Do not adjust its colour or proportions.
```

**A colour that feels wrong**

```text
Màu này lạc. Trong bức ảnh gốc nó nằm ở đâu? Không có thì bỏ, và cho tôi xem hai họa tiết trong họ màu đang có.
```

```text
This colour does not belong. Where is it in the picture we started from? If it is not there, take it out and show me two patterns in the colours we have.
```

**A pack that looks like every other**

```text
Chưa đủ sáng tạo. Đi tìm ba thứ có thật trước, kèm đường dẫn. Nói mỗi cái hay ở đâu. Rồi mới vẽ lại.
```

```text
Not creative enough. Find three real things first, with links. Say what each one does well. Then draw again.
```

**One thing is wrong, the rest is good**

```text
Giữ nguyên phần tôi đã duyệt. Chỉ sửa [chỗ này]. Cho tôi xem khác nhau chỗ nào.
```

```text
Keep what I approved. Change only [this]. Show me the difference.
```

**You want speed, not questions**

```text
Làm tiếp, đừng hỏi. Chỉ dừng khi cần tôi duyệt, khi tốn tiền, hoặc khi có gì gửi ra khỏi máy này. Ghi lại từng chỗ bạn chọn giúp tôi.
```

```text
Go on without asking. Stop only when I must approve something, when it costs money, or when it leaves this machine. Write down each choice you made for me.
```

**A person cut out badly**

```text
Ảnh cắt nền nhìn rẻ tiền. Trả lại nền thật, cho chữ đứng sau lưng người. Cho tôi xem nhiều kiểu trên cùng một tờ.
```

```text
The cut-out looks cheap. Put the real background back and let the letters stand behind the person. Show me several styles on one sheet.
```

**Clothes that look like event shirts**

```text
Không ai mặc cái này lần thứ hai. Quên logo đi. Kể tôi nghe người mặc nó sống thế nào trước, rồi mới vẽ thứ hợp với cuộc sống đó.
```

```text
Nobody would wear this twice. Forget the logo. Tell me first how the person who wears it lives, then draw something for that life.
```

**A chart that looks broken**

```text
Nhìn như thiếu mất cái gì. Mỗi ký hiệu phải tự nói được giá trị của nó. Che dòng chú thích đi rồi xem tôi còn đọc được không.
```

```text
This looks like something is missing. Every sign must say its own value. Cover the caption and check that I can still read it.
```

**A busy opening**

```text
Đầu trang nhiều chữ quá. Giữ một câu và một nút. Phần còn lại đưa xuống dưới, hoặc bỏ.
```

```text
Too much at the top. Keep one sentence and one button. Move the rest down, or drop it.
```

**A part that nobody sees**

```text
[Món này] nằm ở đâu? Liệt kê từng món trong bộ và chỗ của nó. Món nào chưa có chỗ thì cho nó một chỗ, hoặc nói tôi nghe mình làm ra để làm gì.
```

```text
Where does [this part] appear? List every part of the kit and its place. Give the missing ones a place, or tell me why we made them.
```

## Which DESIGN:OS repository does what

**In this kit**

| Repository | What it does here | Steps |
| --- | --- | --- |
| [design-os-brand](https://github.com/jangtrinh/design-os-brand) | The record, the checks, proof sheets, print files, pictures and the book | 1-24 |
| [design-os-origami](https://github.com/jangtrinh/design-os-origami) | Draws the dieline of a folding box in millimetres | 1, 7, 8 |
| [design-os-knowledge-builder](https://github.com/jangtrinh/design-os-knowledge-builder) | Made the fourteen guides, with the source beside each claim. You need it only for a new market or a new material | 3, 5, 6, 8, 9 |
| [design-os-vietnamese](https://github.com/jangtrinh/design-os-vietnamese) | Checks the Vietnamese on the pack | 9, 16, 21, 22 |
| [design-os](https://github.com/jangtrinh/design-os) | Turns the brand's colours into CSS for a website | 13 |

**Can go on from here, not tried with this kit yet**

| Repository | What it does here | Steps |
| --- | --- | --- |
| [design-os-figma-plugin](https://github.com/jangtrinh/design-os-figma-plugin) | Lets your agent bring the mark and colours into the Figma file you have open | 13 |
| [design-os-studio](https://github.com/jangtrinh/design-os-studio) | Draws screens for the brand without Figma | 13 |
| [design-os-svg-animation](https://github.com/jangtrinh/design-os-svg-animation) | Makes the mark move | 13 |
| [design-os-github-page](https://github.com/jangtrinh/design-os-github-page) | Builds a page on GitHub for a project | 14 |
