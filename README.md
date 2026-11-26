# Chrome to IDM for macOS

Hand off direct Chrome downloads to Internet Download Manager running in Wine. Chrome cancels its copy once IDM starts receiving data.

## Install Wine and IDM

1. Open the [Wine macOS releases](https://github.com/Gcenx/macOS_Wine_builds/releases). Under **Assets**, download the `wine-devel-…-osx64.tar.xz` package, extract it, and move **Wine Devel.app** to **Applications**.
2. Download the Windows `.exe` installer from the [official IDM download page](https://www.internetdownloadmanager.com/download.html). Open the installer with **Wine Devel** and follow the setup. Then start IDM in Wine.

## Install the extension

1. Download [Chrome-to-IDM-macOS-v1.2.zip](https://github.com/AMR-aa1405465/chrome-to-idm/releases/download/v1.2/Chrome-to-IDM-macOS-v1.2.zip) and extract it. In Terminal, change to the extracted folder and run `./install-bridge.command`. The installer needs Python 3.9+ at `/usr/bin/python3`.
2. In Chrome, open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and select the extracted `extension` folder.
3. Click a direct download link. Use the extension popup to toggle automatic handoff. Chrome keeps downloading if IDM progress cannot be confirmed.

This is an unofficial integration. Wine and IDM are downloaded separately from their own distribution pages.
