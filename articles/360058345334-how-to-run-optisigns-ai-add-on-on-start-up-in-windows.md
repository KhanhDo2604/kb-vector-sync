# How to run OptiSigns AI Add-on on start up in Windows

Article URL: https://support.optisigns.com/hc/en-us/articles/360058345334-How-to-run-OptiSigns-AI-Add-on-on-start-up-in-Windows
Last updated: 2026-11-25T17:21:26Z

In Windows, you can use Windows' Task Scheduler to set up OptiSigns AI Add-on to run on start up.

It only take a few simple steps

Click **Start** -> Type "**Task Scheduler**" and open it

Then click **Create Basic task**

(Image: mceclip0.png)

Give it a name (e.g. OptiSigns AI Add-on Autostart)

Then click **Next**

(Image: mceclip1.png)

Next in Trigger section select "**When I Log on**"
Please do not select other event like When computer start, it may not work.

(Image: mceclip2.png)

Next in Action section select "**Start a program**"

(Image: mceclip3.png)

Click Browse and browse to optisigns-ai-detection.exe that you've downloaded.

(Image: mceclip4.png)

Then click **Finish**

(Image: mceclip5.png)

---

## Related Articles

- [AI Camera App - Quick Start](https://support.optisigns.com/hc/en-us/articles/27690296225555?ref=related)
- [How to manually install & activate OptiSigns AI Add-on on Linux or Raspberry Pi](https://support.optisigns.com/hc/en-us/articles/360060676993?ref=related)
- [Audience Intelligence (AI Camera) FAQs](https://support.optisigns.com/hc/en-us/articles/360058259834?ref=related)
- [Windows](https://support.optisigns.com/hc/en-us/articles/360034379293?ref=related)

That's all!

Next time your PC start up, it will start OptiSigns AI Detection app, doing it this way will also ensure that it will get started before the OptiSigns Digital Signage Player app start.
