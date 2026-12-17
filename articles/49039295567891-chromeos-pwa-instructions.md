# ChromeOS PWA Instructions

Article URL: https://support.optisigns.com/hc/en-us/articles/49039295567891-ChromeOS-PWA-Instructions
Last updated: 2026-11-25T17:47:44Z

### In this article, we will show how to set up OptiSigns on ChromeOS devices. We go through setting it up on the web app (PWA) and also how to mass provision across numerous Chrome boxes without the use of any Chrome apps.

- [What You'll Need](#WhatYouNeed)
- [Adding OptiSigns Player to a Google Admin Account](#AddingOptiSigns)
- [Adding the OptiSigns Player App as an Extension](#Extension)
- [Mass Provisioning on ChromeOS Devices (OPTIONAL)](#MassProvisioning)
  - [Creating a Mass Provisioning Template on OptiSigns](#Creating)
  - [Adding to Extension Policy and Applying to OptiSigns Player](#ExtensionPolicy)
- [Adding OptiSigns Player to a Private Account](#PrivateAccount)

Chrome boxes are common for large-scale digital signage deployment as there are industrial-grade chrome boxes such as [AOpen Chromebox Commercial 3](https://www.aopen.com/us_en/products_info/Chromebox_Commercial_3/).

Chrome devices are very stable, and provide excellent performance, they can also be managed by Google Chrome Device Management which will simplify your large-scale deployment, ensure enterprise security, and reduce device management overhead. You can learn more about Google's ChromeOS device management [here](https://support.google.com/chrome/a/answer/1289314?hl=en#:~:text=Enforce%20policies%20and%20manage%20apps&text=You%20can%20make%20Wi%2DFi,Manage%20policies%20for%20Chrome%20devices.).

Displaying OptiSigns on a ChromeOS device consists of these broad steps:

1. Adding OptiSigns Player to your Google Admin account
2. Adding the OptiSigns Player app as an extension
3. Mass Provisioning devices (optional)
4. Pushing Content to Your ChromeOS Device

---

> Article: ChromeOS PWA Instructions | Article URL: https://support.optisigns.com/hc/en-us/articles/49039295567891-ChromeOS-PWA-Instructions

## What You'll Need

- An OptiSigns [**Standard plan or higher**](https://www.optisigns.com/pricing) - touch screens require the **Engage** plan or higher.
- [ChromeOS Enterprise Single App](https://chromeos.google/products/device-management/) licenses per device
- An administrator account for the Google Admin console
- ChromeOS devices, [**enrolled in Google Admin Console and organizational unit**](https://support.google.com/chrome/a/answer/1360534?hl=en)

---

## Adding OptiSigns Player to a Google Admin Account

To begin, go to [**Google Admin console**](https://admin.google.com).

Now go to **Menu** → **Devices** → **Chrome** → **Apps & extensions** → **Kiosks**. Select the organizational unit for your signage devices on the left before adding the app.

(Image: chrome os setup part one)

On the bottom left, click the **+ symbol (Add button)**. Then, choose **Add by URL**.

(Image: chromeos setup add by url)

Now copy and paste our OptiSigns PWA URL ([webapp.optisigns.com](https://webapp.optisigns.com)) into the open window. Click **Save**.

(Image: chromeos add by url window)

The OptiSigns app will appear as a kiosk app:

(Image: chromeos setup optisigns app in window)

---

## Adding the OptiSigns Player App as an Extension

Now that OptiSigns is registered, we need to add it as an extension. Click on the **OptiSigns row**, then in the side panel go to the **Extensions** section and click **Add Extension**.

(Image: chromeos app adding extension)

Click this button and choose **Add from Chrome Web Store:**

(Image: add extension from chrome web store)

Now, find the **OptiSigns Digital Signage** app in the Chrome Web Store. Input **foendllmjcjfmcpfkkeinenelpnoinoc** in the **"Search by ID"** field. Then hit **Select.**

(Image: optisigns chrome web store search for id)

Now, you should see that the OptiSigns Digital Signage app has been added to your extensions

(Image: optisigns as chromeos extension)

Technically, your ChromeOS devices are now configured, and can be treated like any other screen in OptiSigns.

If mass-provisioning, keep reading. If not, you can follow our [**Getting Started**](https://support.optisigns.com/hc/en-us/articles/18823504383891-OptiSigns-Getting-Started-Guide)guide to pair the device in OptiSigns, upload content, then get your displays working!

---

> Article: ChromeOS PWA Instructions | Article URL: https://support.optisigns.com/hc/en-us/articles/49039295567891-ChromeOS-PWA-Instructions

## Mass Provisioning on ChromeOS Devices (optional)

Mass provisioning requires two steps:

1. Creating a mass provisioning template on the OptiSigns Portal
2. Adding the JSON of that template into your Policy for Extensions area in Google Admin

### Creating a Mass Provisioning Template on OptiSigns

To create a provisioning template, go to the OptiSigns portal and go to the account menu at the top right of the portal: **Username** → **More** → **Provisioning Templates**.

(Image: provisioning templates)

Hit **Create New Provisioning Template:**

(Image: optisigns create provisioning template)

You'll be asked to set up the template.

(Image: provisioning template creation window)

- **Template Name**: Name of your template, this is for you to distinguish it when you have multiple provisioning templates.
- **Device Name Prefix**: This is used to generate the device name during provisioning.
- **Device Name Suffix**: This is used to generate the device name during provisioning, the default setting will add timestamps as a suffix.
- **Folder**: The folder that provisioned devices are added to.
- **Wi-Fi**: Select from the stored Wi-Fi, need to be created first. Only required if you want to setup WIFI during provisioning. Wi-Fi setup is normally not needed for ChromeOS deployment, since the deployment will be managed in the Google Admin console.
- **Time Zone**: Specify the time zone of the device.
- **Tags**: Specify the tags you want to associate to the devices.
- **Initial Default Content Type**: Used to set the initial content on the device after provisioning.
- **Orientation**: Set the orientation, landscape is the default.
- **Sync Play**: Turns Sync Play on or off. See [Synchronized playback (Sync Play)](https://support.optisigns.com/hc/en-us/articles/4412065189267-Synchronized-playback-Sync-Play-feature) for more information.
- **Location**: Set the location of the device.

#### Advanced

(Image: advanced creation window)

- **If device already paired**: Provides options for devices which have already been paired in OptiSigns and how to handle that:
  - **Add Wifi only**: Adds the additional Wi-Fi as an option and leaves other configurations alone.
  - **Replace Wifi only:** Replaces the Wi-Fi configuration and leaves other configurations alone.
  - **Replace all configuration:** Replaces all configurations on the device.
  - **Do nothing:** Does not overwrite or change any existing configurations on the device.

(Image: wifi options)

Once the template is created, it will be available under the list of provisioning templates. You can download the config file and it will be available for deployment. Click **Download**, then **ChromeOS**.

(Image: adding chromeos to provisioning template)

Your configuration file will be "provisionting-template-<Your Template Name>.txt".

This file contains a JSON object. This is what you will need to set up auto-provisioning in the next step.

(Image: Provisioning template .txt file open in a text editor, showing its one-line JSON with name, type and data values)

---

> Article: ChromeOS PWA Instructions | Article URL: https://support.optisigns.com/hc/en-us/articles/49039295567891-ChromeOS-PWA-Instructions

### Adding to Extension Policy and Applying to OptiSigns Player

Now, go back to [**Google Admin**](http://admin.google.com) and navigate back to the **Apps & Extensions** menu.

Click the **OptiSigns extension**. Under Policy for extensions, paste the JSON from the provisioning-template.txt file you downloaded.

(Image: optisigns provisioning id)

Your JSON value will now appear in the field:

(Image: optisigns provisioning json)

Then click **Save**.

Now your ChromeOS devices are provisioned. Your devices will pick up the policy at the next sync or restart. Follow our [**Getting Started**](https://support.optisigns.com/hc/en-us/articles/18823504383891-OptiSigns-Getting-Started-Guide)guide to pair the device in OptiSigns, upload content, then get your displays working!

---

## Adding OptiSigns Player to a Private Account

If you don't have a Google Admin account, you can still get the OptiSigns PWA to work on ChromeOS devices. Just follow these steps.

First, go to the Chrome Web Store and **Search extensions and themes:**

(Image: Chrome Web Store home page, arrows on the store logo and the Search extensions and themes box)

Search **OptiSigns Digital Signage** and select it.

(Image: Chrome Web Store search results for OptiSigns Digital Signage, arrow on the OptiSigns extension)

Click **Add to Chrome** and wait for it to install.

(Image: OptiSigns Digital Signage extension page in the Chrome Web Store, arrow on the Add to Chrome button)

You can go to **Chrome menu (More)** → **Extensions** → **Manage Extensions** → **My Extensions** to see if it successfully downloaded:

(Image: Chrome Extensions page, My extensions tab, arrow on the installed OptiSigns Digital Signage extension)

Now you can launch OptiSigns from the ChromeOS Launcher on any ChromeOS device (TV, etc.):

(Image: ChromeOS Launcher open from the bottom-left corner, arrow on the OptiSigns app icon)

---

> Article: ChromeOS PWA Instructions | Article URL: https://support.optisigns.com/hc/en-us/articles/49039295567891-ChromeOS-PWA-Instructions

## Related Articles

- [Set Up, Add, or Unpair a Screen](https://support.optisigns.com/hc/en-us/articles/360016374813?ref=related)
- [Android TV / ChromeCast](https://support.optisigns.com/hc/en-us/articles/1500004699122?ref=related)
- [Windows](https://support.optisigns.com/hc/en-us/articles/360034379293?ref=related)
- [Kiosk Setup Hub](https://support.optisigns.com/hc/en-us/articles/44650391786131?ref=related)
- [Enabling Lock Down Mode on Touch Screen Devices](https://support.optisigns.com/hc/en-us/articles/30310366838803?ref=related)

### That's all!

OptiSigns is the leader in [digital signage software](https://www.optisigns.com/). If you have any additional questions, concerns or any feedback about OptiSigns, feel free to reach out to our support team at [support@optisigns.com](mailto:support@optisigns.com).
