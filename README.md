# HelloBitz Virtual Camera (Zero-OBS Windows App)

Captures any live AI face-swap video from any website at **30 or 60 FPS (720p/1080p)** and outputs it as a real Windows webcam (**Unity Video Capture**) usable in Chrome, Facebook, TikTok, YouTube, Twitch, Zoom, Google Meet, and any other site or app—without OBS Studio.

## Build Windows `.exe` with GitHub Actions (No Python Needed on PC)

1. Create a new GitHub repository (public or private).
2. Upload all files from this ZIP (including `.github/workflows/build-windows-exe.yml`).
3. Open the **Actions** tab on GitHub → click **Build HelloBitz Virtual Camera (Windows EXE)** → click **Run workflow**.
4. Wait ~2–3 minutes, then download the **`HelloBitz_Virtual_Camera_Windows`** artifact ZIP from the completed run.

## Install & Test on Windows (2 Minutes)

1. Extract the downloaded artifact ZIP onto your **`C:` drive** (for example: `C:\HelloBitz_Camera\`).
2. Open the **`Driver`** folder → right-click **`Install.bat`** → select **Run as Administrator** (only needed once; you will see two success dialogs registering the 32-bit and 64-bit virtual webcam drivers).
3. Double-click **`HelloBitz_Virtual_Camera.exe`**.
4. Open any live face-swap website in Chrome, click **Select Video Area** in the app, drag a box over the live video, and click **▶ Start Virtual Camera**.
5. Open a second browser tab (Facebook, Google Meet, Zoom, Twitch, YouTube, etc.) and select **`Unity Video Capture`** as your webcam!
