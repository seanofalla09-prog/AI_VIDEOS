# Metro Manila environmental monitoring

[Download the VS Code project](StationProject-VSCode.zip) · [PDF answers](Embedded-Systems-Answers.pdf) · [Word answers](Embedded-Systems-Answers.docx) · [Original exam ZIP](Embedded-Systems-Project.zip)

[Open the project in VS Code for the Web](https://vscode.dev/github/seanofalla09-prog/AI_VIDEOS/tree/main/Embedded-Systems-IoT) · [GitHub project](https://github.com/seanofalla09-prog/AI_VIDEOS/tree/main/Embedded-Systems-IoT)

## Connect the website to desktop VS Code

1. Extract **StationProject-VSCode.zip**. In VS Code, use **File → Open Folder** to open the **StationProject** folder containing `dashboard.html` and `stations.json`.
2. Open the dashboard in a separate desktop Chrome or Edge window. The hosted website and the local `dashboard.html` both support file selection.
3. Click **Connect VS Code → Choose stations.json**. Select the same file you see in VS Code.
4. Change Manila’s `temperature` from 31 to 32 in VS Code. Save the file. The selected map reading and comparison bars update within about two seconds while the page is active. Keep IDs A, B and C. Use numbers for both fields.
5. Choose **Disconnect** to stop reading the file. Refreshing the hosted page also clears the selection. The browser reads only the selected JSON file, keeps the data local and never writes to it.

Use **Load once** for a snapshot, or select the file again after saving on a browser without automatic file access. If the website opens inside another app, open it directly in desktop Chrome or Edge.

## Run the interface on your computer

- **No installation required** to open `dashboard.html` in a browser. Inside VS Code, press **F5** and choose **Dashboard in Chrome** or **Dashboard in Edge**. The browser must be installed.
- **Automatic preview** with Python 3.11 or newer works in other browsers too. Choose **Terminal → Run Build Task** in desktop VS Code or run `python preview.py` on Windows and `python3 preview.py` on macOS or Linux. The script opens the dashboard and watches `stations.json`. Stop with Ctrl+C. It requires no third-party packages.
- **Editing the website** works in `dashboard.html`. Save and refresh the local tab to see layout or JavaScript changes. These edits stay local and do not automatically deploy to the hosted site. VS Code for the Web edits the GitHub files. Use the desktop folder for the local file connection and Python tasks.
- **Real sensor data** uses the separate ThingSpeak steps below. Keep all Read and Write API Keys out of the website, JSON file and repository.

![DHT22 wiring](Wiring.svg)

## Open the working example

Open **dashboard.html** in a modern browser. It runs offline. Choose a marker or station row, then switch between Temperature and Humidity. **Case study** uses the three supplied readings. **Sample marker** shows the separate illustrative STATION-001 example. The sample's Connected label is part of that illustration. No timestamp or connection has been inferred for the case study.

| Site | City | Latitude | Longitude | Temperature | Relative humidity |
|---|---|---:|---:|---:|---:|
| A · STATION-001 | Manila | 14.5995 | 120.9842 | 31 °C | 70% |
| B · STATION-002 | Quezon City | 14.6760 | 121.0437 | 28 °C | 82% |
| C · STATION-003 | Makati | 14.5547 | 121.0244 | 34 °C | 65% |

## Prepare the station

1. Use Raspberry Pi Imager to write Raspberry Pi OS Bookworm (32-bit, Python 3.11) to a spare microSD card. Writing an image erases that card. Configure your user, country and Wi-Fi credentials in Imager. This package targets a Pi 4 Model B with the 40-pin header.
2. Unplug the Pi. See **Wiring.svg**. Face the bare DHT22 grille toward you with leads down. Connect DHT pin 1 to Pi physical pin 1 (3.3 V), pin 2 to physical pin 12 (GPIO18), leave pin 3 open, and wire pin 4 to physical pin 6 (GND). Put a 4.7 kΩ resistor between DHT pins 1 and 2. Do not apply 5 V to the GPIO. A three-pin breakout has a different layout. Follow its printed labels and check for an onboard pull-up.
3. Boot with a 5 V, 3 A USB-C supply. Confirm network access. Extract the project into ~/StationProject on the Pi. In Bash, run the following.

```bash
cd ~/StationProject
sudo apt update
sudo apt install -y python3-venv python3-pip python3-rpi.gpio libgpiod2
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "import board, adafruit_dht, requests; print(board.D18)"
```

Use the normal Pi user with GPIO access. Check group membership with `groups`. If gpio is missing, an administrator can run `sudo usermod -aG gpio "$USER"` from that user's account. Sign out and back in and reactivate the environment. The package names above are specific to Bookworm.

## Create and write the ThingSpeak channel

1. At https://thingspeak.mathworks.com sign in or register and verify a MathWorks account. Check license eligibility and capacity. In Channels > My Channels choose New Channel. Keep it private. Give the channel a name such as STATION-001 Manila.
2. Enable Field 1 for Temperature (°C) and Field 2 for Relative humidity (%). Select Show Channel Location, enter the site's coordinates as decimal numbers, and save. Record its Channel ID. Open API Keys and copy its Write API Key for the Pi and a Read API Key for the dashboard. Keep the keys separate and private.
3. Match STATION to the channel. Choose A, B or C. The following commands prompt for the secret without storing its value in the command history. They send real readings when run on a configured device.

```bash
export STATION=A
read -rsp "Write API key: " WRITE_API_KEY
echo
export WRITE_API_KEY
python monitor.py
```

Press Ctrl+C to stop. Run `unset WRITE_API_KEY` afterward. Valid sensor pairs are sent together over HTTPS. Expect a positive entry ID and a matching field pair in Private View. A zero response is a failure. If a request times out, check the feed before resending. The normal interval between cycle starts is 20 seconds. An overrun causes a full pause to avoid rapid retries. Use one channel per site. For three continuous stations budget 4,730,400 messages per 365 days and use a suitable commercial license for a company deployment.

## Read private channels on the same computer

Use a second Bash terminal. Open the project and activate the environment again. A dashboard-only machine only needs Python 3.11 or later and the requests library. Enter the actual channel ID and Read API Key for each configured site. The example starts with A.

```bash
cd ~/StationProject
source .venv/bin/activate
read -rp "Channel ID A: " CHANNEL_A
read -rsp "Read API key A: " READ_KEY_A
echo
export CHANNEL_A READ_KEY_A
python serve.py
```

To include B and C, repeat the three input and export steps for CHANNEL_B and READ_KEY_B, then CHANNEL_C and READ_KEY_C, before starting serve.py. Use distinct channel IDs. The server binds only to 127.0.0.1. Visit http://127.0.0.1:8765/ in a recent browser on that computer. Ctrl+C stops it. Close the terminal afterward to clear its variables. Do not put keys in HTML, shared files, screenshots or a public repository.

**ThingSpeak** mode reads the latest JSON entry for each configured channel every 20 seconds with location=true. Each record needs field1, field2, latitude, longitude and created_at. The browser receives only the station label, measurements, location and timestamp or an error. The last update appears in Philippine time. Only entries 0–60 seconds old at refresh are considered recent. Synchronize the computer clock. A stale entry can still be inspected. Invalid channels show an error without using demo values. The offline map is framed for the three assigned sites in Metro Manila. A different study area needs a different map extent and labels.

## Verify the software without a sensor

With Python 3.11 or later and requests installed, run `python -m unittest -v` in this directory. These tests simulate hardware and ThingSpeak. They send no data. Verify actual wiring and channel access separately on the target Pi.

## Documentation and attribution

- [Raspberry Pi GPIO documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio)
- [Adafruit DHT driver and examples](https://github.com/adafruit/Adafruit_CircuitPython_DHT)
- [ThingSpeak channel setup](https://www.mathworks.com/help/thingspeak/collect-data-in-a-new-channel.html) and [channel properties](https://www.mathworks.com/help/thingspeak/channel-settings.html)
- [ThingSpeak Write Data](https://www.mathworks.com/help/thingspeak/writedata.html) and [Read Last Entry](https://www.mathworks.com/help/thingspeak/readlastentry.html)
- [ThingSpeak licensing FAQ](https://thingspeak.mathworks.com/pages/license_faq)
- Boundaries by NAMRIA and PSA via [OCHA COD-AB](https://data.humdata.org/dataset/cod-ab-phl), [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/), adapted from [James Faeldon's Philippine boundary maps](https://github.com/faeldon/philippines-json-maps). The simplified and projected map includes the MIT notice inside dashboard.html.
