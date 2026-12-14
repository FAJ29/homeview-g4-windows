# Windows host setup

The gaming PC draws every screen. The iMac G4 shows the screens and sends taps. One Ethernet cable joins them. Voice is
parked in this edition.

```
iMac G4  10.77.0.2  ──── Ethernet cable ────  10.77.0.1  Gaming PC (Windows)
HomeView.jar viewer                           relay.py :8090  →  server.py :8878 (headless Chrome)
```

You do not need an HDMI dummy plug. Chrome draws the screens off-screen.

## Parts

| Part | Note |
| --- | --- |
| iMac G4, Mac OS X 10.3, 10.4 or 10.5 | Java 1.4 or later. The 15 inch screen is 1024 × 768, which is the render size. |
| Ethernet cable | Any normal cable. The PC port swaps the wires itself. |
| Free Ethernet port on the PC | If the only port goes to the router, add a USB 3 Ethernet adapter. |
| USB stick | To move `HomeView.jar` to the G4. |
| Python 3.12 for Windows | From python.org. Tick "Add python.exe to PATH". |
| Google Chrome | Normal desktop install. |

## Part 1: the cable (PC side)

Do these in **PowerShell as Administrator** (Start menu, type `PowerShell`, right-click, **Run as administrator**).
Type one command per line.

1. Plug the cable into the PC and into the iMac. Turn the iMac on.
2. List the network ports:

   ```powershell
   Get-NetAdapter
   ```

   Find the port the cable is in. Its **Status** is `Up`, and it is **not** the port to your router. Note its **Name**,
   for example `Ethernet 2`. Stop and report if no port shows `Up`.
3. Give that port the fixed address. Change `Ethernet 2` to the name from step 2:

   ```powershell
   New-NetIPAddress -InterfaceAlias "Ethernet 2" -IPAddress 10.77.0.1 -PrefixLength 24
   ```

   Do not set a gateway. A gateway here would steal your internet traffic.
4. Let the G4 reach the relay port, and nothing else:

   ```powershell
   New-NetFirewallRule -DisplayName "HomeView relay (G4 cable)" -Direction Inbound -Protocol TCP -LocalPort 8090 -RemoteAddress 10.77.0.0/24 -Action Allow -Profile Any
   ```

5. Check: `Get-NetIPAddress -IPAddress 10.77.0.1` shows the address. Expected result: one line with `10.77.0.1`.

## Part 2: the cable (G4 side)

1. On the G4, open **Apple menu > System Preferences > Network**.
2. In **Show**, choose **Built-in Ethernet**. On the **TCP/IP** tab, set **Configure IPv4** to **Manually**.
3. **IP Address**: `10.77.0.2`. **Subnet Mask**: `255.255.255.0`. Leave **Router** and **DNS** empty. Click **Apply Now**.
4. Open **Terminal** (Applications > Utilities) and type `ping -c 3 10.77.0.1`. Expected result: three replies. Stop and
   report if you see `Request timeout`.

## Part 3: HomeView on the PC

In a **normal** PowerShell window (not Administrator):

1. Get the code (change the folder if you like):

   ```powershell
   cd $HOME
   ```

   ```powershell
   git clone https://github.com/FAJ29/homeview-g4-windows.git
   ```

   ```powershell
   cd homeview-g4-windows
   ```

2. Make the Python environment and install the packages:

   ```powershell
   py -3.12 -m venv .venv
   ```

   ```powershell
   .venv\Scripts\python.exe -m pip install -r requirements-windows.txt
   ```

3. Make your settings file:

   ```powershell
   Copy-Item config.windows.example.json config.json
   ```

   ```powershell
   notepad config.json
   ```

   - `calendar_ics`: paste your private calendar link. Google: **calendar.google.com > Settings > (your calendar) >
     Integrate calendar > Secret address in iCal format**. Leave it empty to skip the calendar.
   - `music.sonos_room`: the room name of the Sonos by the TV, as the Sonos app shows it. Empty = the first speaker found.
   - Save and close Notepad.
4. Try it by hand. Open two PowerShell windows in the project folder. In the first:

   ```powershell
   windows\run.cmd server.py
   ```

   In the second:

   ```powershell
   windows\run.cmd relay.py
   ```

5. On the PC, open **http://127.0.0.1:8878/remote** in Chrome. Expected result: the control page with the Home screen.
   Click **Demo info** to see every screen. Logs are in `logs\server.log` and `logs\relay.log`.
6. On the G4, open Safari and go to **http://10.77.0.1:8090/**. Expected result: the Home screen, refreshed every 10
   seconds. Stop and report if Safari cannot connect.

## Part 4: the viewer on the G4

1. Copy `g4-viewer\prebuilt\HomeView.jar` to a USB stick. On the G4, make a folder `HVViewer` in your home folder and
   copy the jar into it.
2. In Terminal on the G4:

   ```bash
   echo "http://10.77.0.1:8090" > ~/HVViewer/server.txt
   ```

   ```bash
   cd ~/HVViewer && java -jar HomeView.jar
   ```

   Expected result: HomeView goes full screen. **Esc** or **Cmd-Q** quits.
3. If the prebuilt jar fails to start, build it on the G4 instead: copy the whole `g4-viewer` folder over and run
   `sh build.sh` in it (needs the Xcode Tools from the install disc).
4. To start it at log-in: **System Preferences > Accounts > Login Items**, add `HomeView.jar`. Turn on automatic
   log-in. In **Energy Saver**, set display sleep to **Never**. The viewer sleeps the screen itself from 1 to 6 AM.

## Part 5: start with Windows

1. Stop the two hand-started windows from Part 3 (Ctrl+C in each).
2. In **PowerShell as Administrator**, in the project folder:

   ```powershell
   powershell -ExecutionPolicy Bypass -File windows\install-tasks.ps1
   ```

   Expected result: `Installed and started HomeView server` and the same for `relay`.
3. Restart the PC. Without logging in, check the G4: the screen comes back within about a minute.
4. To remove the tasks: `powershell -ExecutionPolicy Bypass -File windows\install-tasks.ps1 -Remove`.

## Known limits

- Voice ("Hey Apple") needs a Mac and is parked. The Home screen still shows voice hints.
- Clock is 12-hour, as in the original.
- Home Assistant works if you add it, but it is not tested on Windows.
- The prebuilt jar was compiled with JDK 8 for Java 1.4 (`-source 1.4 -target 1.4`). It is not yet tested on a real G4.
