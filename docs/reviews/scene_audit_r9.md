# Scene audit: arthur_r9.blend

Blender 5.3.1. Scenes: Arthur. Frame 1. Engine BLENDER_WORKBENCH. Active camera: CAM_front.

## Objects

| type | count |
|---|---|
| ARMATURE | 1 |
| CAMERA | 4 |
| EMPTY | 1 |
| MESH | 12 |

## Meshes

| object | verts | faces | non-manifold edges | loose parts (largest sizes) | modifiers | vertex groups | empty groups | unweighted verts | materials |
|---|---|---|---|---|---|---|---|---|---|
| Arthur_body_skin | 284702 | 569396 | 0 | 2 (143524, 141178) | rig(ARMATURE) | 38 | 0 | 0 | mat_body_skin |
| Arthur_boots | 262489 | 525166 | 0 | 4 (132138, 128749, 1040) | rig(ARMATURE) | 4 | 0 | 0 | mat_boots |
| Arthur_eye_L | 482 | 512 | 0 | 1 (482) | - | 0 | 0 | 482 | mat_eye.001 |
| Arthur_eye_R | 482 | 512 | 0 | 1 (482) | - | 0 | 0 | 482 | mat_eye |
| Arthur_hair | 1028580 | 2057632 | 0 | 1 (1028580) | rig(ARMATURE) | 1 | 0 | 0 | mat_hair |
| Arthur_head | 283488 | 566506 | 468 | 1 (283488) | rig(ARMATURE) | 3 | 0 | 0 | mat_head |
| Arthur_pupil_L | 482 | 512 | 0 | 1 (482) | - | 0 | 0 | 482 | mat_pupil.001 |
| Arthur_pupil_R | 482 | 512 | 0 | 1 (482) | - | 0 | 0 | 482 | mat_pupil |
| Arthur_shorts | 134740 | 269476 | 0 | 1 (134740) | rig(ARMATURE) | 4 | 0 | 0 | mat_shorts |
| Arthur_socks | 58918 | 117636 | 196 | 2 (29460, 29458) | rig(ARMATURE) | 2 | 0 | 0 | mat_socks |
| Arthur_suspenders | 123770 | 247516 | 0 | 6 (53516, 52232, 4642) | rig(ARMATURE) | 4 | 0 | 0 | mat_suspenders |
| Arthur_sweater | 201852 | 403700 | 0 | 1 (201852) | rig(ARMATURE) | 11 | 0 | 0 | mat_sweater |

## Armatures

- Arthur_rig: 59 bones (48 deforming), 59 pose bones, constraints 6, action arthur_rest
  - bones: root, hips, spine_01, spine_02, spine_03, neck, head, jaw, eye_target, clavicle.L, upper_arm.L, forearm.L, hand.L, index_1.L, index_2.L, index_3.L, middle_1.L, middle_2.L, middle_3.L, ring_1.L, ring_2.L, ring_3.L, pinky_1.L, pinky_2.L, pinky_3.L, thumb_1.L, thumb_2.L, clavicle.R, upper_arm.R, forearm.R, hand.R, index_1.R, index_2.R, index_3.R, middle_1.R, middle_2.R, middle_3.R, ring_1.R, ring_2.R, ring_3.R, pinky_1.R, pinky_2.R, pinky_3.R, thumb_1.R, thumb_2.R, thigh.L, shin.L, foot.L, thigh.R, shin.R, foot.R, hand_ik.L, elbow_pole.L, foot_ik.L, knee_pole.L, hand_ik.R, elbow_pole.R, foot_ik.R, knee_pole.R

## Transforms

Unapplied scale/rotation: 
- Arthur_eye_L: scale (1.000, 1.000, 1.000), rotation (-1.688, 0.000, 0.000)
- Arthur_eye_R: scale (1.000, 1.000, 1.000), rotation (-1.688, 0.000, 0.000)
- Arthur_pupil_L: scale (1.000, 1.000, 1.000), rotation (-1.688, 0.000, 0.000)
- Arthur_pupil_R: scale (1.000, 1.000, 1.000), rotation (-1.688, 0.000, 0.000)

## Materials

- mat_body_skin: users 1, nodes yes, viewport colour (0.62, 0.47, 0.37)
- mat_boots: users 1, nodes yes, viewport colour (0.14, 0.10, 0.08)
- mat_eye: users 1, nodes yes, viewport colour (0.86, 0.83, 0.76)
- mat_eye.001: users 1, nodes yes, viewport colour (0.86, 0.83, 0.76)
- mat_hair: users 1, nodes yes, viewport colour (0.30, 0.20, 0.15)
- mat_head: users 1, nodes yes, viewport colour (0.62, 0.47, 0.37)
- mat_pupil: users 1, nodes yes, viewport colour (0.04, 0.03, 0.03)
- mat_pupil.001: users 1, nodes yes, viewport colour (0.04, 0.03, 0.03)
- mat_shorts: users 1, nodes yes, viewport colour (0.24, 0.19, 0.15)
- mat_socks: users 1, nodes yes, viewport colour (0.86, 0.83, 0.76)
- mat_suspenders: users 1, nodes yes, viewport colour (0.16, 0.12, 0.09)
- mat_sweater: users 1, nodes yes, viewport colour (0.62, 0.46, 0.20)

## Data packing

- Images: 0 (0 packed, 0 external)
- Linked libraries: 0
- Fonts: 0, sounds: 0, movie clips: 0
- Actions: arthur_rest; cameras: CAM_back, CAM_front, CAM_side, CAM_threeq; collections: Arthur, Cameras

Notes: eyes and pupils are bone-parented to the head bone, so their non-zero rotation is the parent-inverse, not an unapplied transform; they carry no vertex groups by design. Non-manifold edges on head and socks are open rims (neck cut, sock cuffs).
