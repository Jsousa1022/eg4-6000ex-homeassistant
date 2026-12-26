# EG4 EX for Home Assistant

Home Assistant custom integration for the **EG4 6000EX** (including the 6000EX-48HV). It reads the inverter through the same Wi-Fi path used by the **EG4 EX** phone app.

Repository: [https://github.com/Jsousa1022/eg4-6000ex-homeassistant](https://github.com/Jsousa1022/eg4-6000ex-homeassistant)

This integration is for the older Voltronic-based 6000EX. The EG4 6000XP, 18kPV, and other Luxpower models use EG4 Monitor (`monitor.eg4electronics.com`) and a different protocol.

## Why this approach

The EG4 EX Android app is published as `com.eybond.smartclient.EG4` (Play Store name **EG4 EX LLC**, version 1.2.3.1). Its support contact is `zhengshengjie@eybond.com`, and its privacy policy is hosted on `app.shinemonitor.com` under the name **EG4 EX Monitoring**. That identifies EG4 EX as a rebrand of Eybond **SmartClient / SmartESS**, whose cloud is **ShineMonitor**.

The official 6000EX-48 manual also documents the **SolarPower** app for the same Wi-Fi module. SolarPower, WatchPower, SmartESS, and DessMonitor are sibling Eybond portals that speak the same signed HTTP API. The Wi-Fi dongle joins the home network and uploads readings to that cloud. Home Assistant signs in with the same account the phone app uses and polls the cloud. The dongle usually reports about every five minutes, so this integration polls every two minutes by default.

A local Wi-Fi option exists for some Eybond collectors: Home Assistant can send a UDP redirect on port 58899 so the dongle dials the local machine on TCP 8899. That path is a poor default for the 6000EX:

- The 6000EX speaks the Voltronic **PI18** serial protocol (`Q1`, not `QPIGS`).
- Community local collectors still report PI18 discovery failures and dropouts.
- Taking over the dongle can hide the inverter from the EG4 EX app.
- Newer collector firmware is not guaranteed to accept the local redirect.

If you need faster local data, the reliable alternative is a USB or RS232 cable from the 6000EX to a Raspberry Pi running Solar Assistant or `mpp-solar` with protocol PI18. That is a wired serial link, not the Wi-Fi dongle.

This integration therefore uses **cloud polling**. It does not guess a local protocol.

Protocol details come from the public ShineMonitor API documentation and from community projects that already speak this cloud: [shinemonitor-api](https://github.com/davidsmfreire/shinemonitor-api), [Inverterly](https://github.com/umarz317/inverterly), [ha-dessmonitor](https://github.com/andreas-glaser/ha-dessmonitor), and [mpp-solar](https://github.com/jblance/mpp-solar) for the 6000EX PI18 field meanings. Those projects keep their own licenses; this repository is MIT and does not copy their source.

## What you need

- An EG4 6000EX whose Wi-Fi dongle is already online
- The **EG4 EX** app (or SolarPower, if that is the account you actually use) showing live data
- The app **username and password**
- Home Assistant with [HACS](https://hacs.xyz/) installed, or the ability to copy files into `config/custom_components`
- Internet access from Home Assistant to the ShineMonitor cloud

You do **not** need the dongle IP address for this integration. The dongle part number (PN) is useful if you ever re-register the collector in the app, but setup discovers it from the account.

Leave the default company key unless EG4 or your installer gave you a different one. That key identifies the phone app; it is not your password.

## Install with HACS

1. Open HACS.
2. Open the menu (three dots) and choose **Custom repositories**.
3. Add `https://github.com/Jsousa1022/eg4-6000ex-homeassistant` and set the category to **Integration**.
4. Install **EG4 EX**.
5. Restart Home Assistant.

## Install by copying files

1. Copy the folder `custom_components/eg4_ex` into your Home Assistant `config/custom_components` folder. The result should look like `config/custom_components/eg4_ex/manifest.json`.
2. Restart Home Assistant.

## Set up the integration

1. In Home Assistant, go to **Settings → Devices & services → Add integration**.
2. Search for **EG4 EX**.
3. Enter the same username and password you use in the EG4 EX app.
4. Leave the company key as the default unless you were given another one.
5. If the account has more than one inverter, pick the 6000EX.

If sign-in fails, confirm you can still open the inverter in the EG4 EX app. Accounts created in SolarPower, WatchPower, or SmartESS may live on a sibling Eybond portal; this integration tries those app identities after EG4 EX.

## Sensors

When the cloud reports the value, Home Assistant creates:

| Sensor | Use |
| --- | --- |
| PV1 power, PV2 power, PV power | Solar production, watts |
| PV1 voltage, PV2 voltage | String voltage |
| Battery state of charge, voltage, current, power | Battery |
| AC input voltage and frequency | Grid or generator input. The 6000EX uses one AC input for either source. |
| Load power, apparent power, voltage, frequency, load percent | Inverter output |
| PV energy today, PV energy total | Energy dashboard solar production |
| Inverter status, fault, last report | Health |
| Problem, Online | Binary sensors |

PV energy total is the sensor to add as **Solar production** on the Energy dashboard.

Battery current and battery power are calculated from the reported charge and discharge currents. Positive battery power means the battery is charging.

The cloud often omits a measured AC-input wattage and separate generator counters. Those sensors stay hidden rather than showing a guessed number.

## Optional writes

Writes are **off** by default. To turn them on, open the integration, choose **Configure**, and enable **Enable inverter setting writes**.

When the inverter advertises the setting, Home Assistant then adds entities whose names start with **Write:**

- Write: output source priority
- Write: charger source priority
- Write: max charging current
- Write: max AC charging current

The 6000EX manual documents total charging current and AC charging current as 10 A to 120 A in 10 A steps. Changing one of these sends a command through the EG4 EX cloud to the inverter. A wrong charging current can damage a battery. Factory reset, output voltage, and output frequency are never offered.

The cloud can take several minutes to show a change. A cloud write is accepted by the platform even when the inverter has not yet applied it.

## Troubleshooting

- **Invalid auth:** use the EG4 EX or SolarPower app login, not an EG4 Monitor login.
- **No devices:** the dongle is not registered to this account, or it is registered under a different app. Open EG4 EX and confirm the inverter is listed.
- **Stale values:** the dongle reports on its own schedule. Check that the dongle still has internet and that EG4 EX shows a recent timestamp.
- **Missing PV2 sensors:** that 6000EX only reported one PV string.

## Development

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install pytest-homeassistant==2026.12.3
pytest
```

Tests use sample ShineMonitor responses. They do not talk to a real inverter.
