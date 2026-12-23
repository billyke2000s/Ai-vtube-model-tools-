# What good looks like

[Home](../README.md) · [Full guide](master-guide.md) · [Fix a problem](diagnostics.md)

Use this page to judge a model honestly. It works for people and for AI assistants.

**A file with no errors is not a good avatar.** Tools can prove the file opens and the face moves. Only looking at it can tell you whether it is any good.

## The photo sheet

```sh
node verify/photos.mjs "../avatars/avatar.vrm" "../avatars/sheet.png"
```

![Sixteen labelled views of Midnight Violet: all sides, arm raised, knee bent, head turned, face close-ups, eyes shut, wink, mouth open and smiling](figures/photo-sheet.webp)

*This is the sheet for Midnight Violet 19. Your character will look different. What matters is that every view holds up.*

## Check every picture

| Picture | Good | Not good enough |
| --- | --- | --- |
| Front and 3/4 | You recognise the character straight away | The face, hair or proportions have drifted from the original |
| Side and back | It looks finished from here too | Flat face, holes, smeared texture, or hair stuck to the shoulders |
| Arm raised, both views | The sleeve and armpit stretch smoothly | The chest or top is dragged up, or the shoulder collapses |
| Knee and elbow bent | One surface that bends | Separate pieces, a pinch like a folded straw, or a gap |
| Head turned | The neck twists and the hair follows | The collar or body turns with it, or hair goes through the neck |
| Under the chin | A clean jaw and throat | Holes, dark patches, or the inside of the head showing |
| Eyes shut | Two lids meeting in a neat line | An eye showing at the corner, or a squashed eyeball |
| Wink | One eye shuts and the other does not change | Both move, or the cheek jumps |
| Mouth open | Lips, teeth, tongue and a dark interior | A flat black shape, or teeth through the lips |
| Smile and talking | Still looks like one natural mouth | Lips cross, the corners tear, or it looks angry |

If you are not sure whether something is wrong, zoom in. If it still looks odd, it is wrong.

## Instant fails

- **It is made of simple shapes.** Balls for the head and hands and tubes for the limbs is not a finished character, whatever the checker says.
- **It is not the creator's character any more.**
- **The face does not move,** or only pretends to.
- **It only looks right from the front.**

The [strict check](../README.md#check-it-is-a-real-avatar) catches the first one when the shapes are balls, and it catches missing or fake blinks and mouths. The rest needs eyes.

## Midnight Violet's numbers

These come from running the strict check on version 19. They show what a working face measures. They are **not targets**. Each character needs its own.

| Measured | Result |
| --- | --- |
| Surface made of loose balls | 1% |
| Points that bend at each elbow | 604 and 656 |
| Points that bend at each knee | 359 and 373 |
| Eyelid movement in a full blink | 1.04% of body height |
| Mouth movement for "aa" | 1.24% of body height |
| Mouth movement for "ih", "ou", "ee", "oh" | 0.35%, 0.59%, 0.43%, 0.98% |

## Before you call it finished

- [ ] The strict check has no fails.
- [ ] Someone has looked at all sixteen pictures.
- [ ] It still matches the original from the same angles.
- [ ] It has been opened in the real app, on the real device.
- [ ] A blink, speech, a smile, a quick head turn and a wave were tried with the camera on.
- [ ] Anything still wrong is written down.
