# Per-angle reference crops

Cut from `../page01_img0.png` (1672x941) at y 10–305, scaled 3x, used by
`tools/review/compare.py` for matched side-by-sides.

| File | x range in page01_img0 | View | `--ref-box` used |
|---|---|---|---|
| ref_t0_front.png | 425–605 | front | 50,25,540,880 |
| ref_t1_threeq.png | 605–775 | front three-quarter | auto |
| ref_t2_side.png | 775–945 | side | 120,15,420,880 |
| ref_t3_backq.png | 945–1120 | rear three-quarter | auto |
| ref_t4_back.png | 1110–1290 | back | auto |

Example:
`python tools/review/compare.py docs/reference/turnaround/ref_t0_front.png renders/arthur/v2/turn_front.png out.png --ref-box 50,25,540,880`
