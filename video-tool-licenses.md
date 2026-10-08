# Video tool licence check

How five "free AI tools that make you money" hold up against their actual licence terms.

| Tool | Licence | Commercial use | Main cost |
|---|---|---|---|
| Remotion | Remotion License (custom) | Free for individuals and companies of up to 3 people; 4+ need a paid licence (from $100/month) | Licence fee for larger teams |
| PersonaLive | Apache 2.0 | Yes | Your own GPU (single 12GB card) |
| RedInk | CC BY-NC-SA 4.0 | **No** (non-commercial) | Google Gemini / Nano Banana Pro API calls |
| AutoClip | MIT | Yes | Tongyi Qianwen LLM API, substantial compute |
| OpenHands | MIT (except `enterprise/`) | Yes | Whichever LLM API it runs on |

## Notes per tool

- **Remotion**: You can't copy or modify Remotion to sell, rent or relicense your own version of it. Making videos for clients is fine.
- **PersonaLive**: An academic project. It's a diffusion-based framework that animates portraits in real time for live streaming, and the paper was accepted at CVPR 2026. "Free" means you supply the hardware.
- **RedInk**: Built for Xiaohongshu (RedNote) posts. NC stands for non-commercial, so using it to make money conflicts with the licence. This is the biggest problem in the list.
- **AutoClip**: Commercial use is fine under MIT. The AI analysis depends on the Tongyi Qianwen LLM.
- **OpenHands**: Everything outside the `enterprise/` directory is MIT. In practice the cost is the LLM API.

## On the "blew up this week" claim

AutoClip was created about 10 months before the listing was captured, and Remotion has been around for several years. The listing looks like a recycled trending-repos list, not a set of new tools.

## Recommendation

- **Remotion** for templated animated sequences.
- **AutoClip** for cutting Shorts out of long-form videos.
- Avoid **RedInk** for paid work.

The Google Doc "guide" attached to the original post was not opened. It's a lead magnet, and the links below go straight to the source.

## Sources

- [GVCLab/PersonaLive](https://github.com/GVCLab/PersonaLive)
- [HisMax/RedInk](https://github.com/HisMax/RedInk)
- [Remotion licence](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md)
- [Remotion pricing](https://www.remotion.pro/license)
- [AutoClip on SourcePulse](https://www.sourcepulse.org/projects/16284763)
- [OpenHands docs](https://docs.openhands.dev/)
