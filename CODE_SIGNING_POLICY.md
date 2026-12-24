# Code signing policy

IqamaLock is not signed yet. We plan to apply to the [SignPath Foundation](https://signpath.org), which signs open-source programs for free. This page will be updated when that changes.

## How releases are made

- Every release is built by GitHub Actions from the source in this repository. See [`build.yml`](.github/workflows/build.yml).
- Only `IqamaLock.exe` built that way would be signed, and each release would be approved by hand.

## Roles

- Author, reviewer and approver: the owner of this repository.
- Changes from anyone else are reviewed by the owner before they are merged.
- Everyone with one of these roles must use two-factor authentication.

## Privacy

This program does not send any information to other computers. If you press "Use my location", it asks Windows for your location to find the nearest city; Windows may use Microsoft's location service for that. Settings and history stay on your PC, in `%APPDATA%\IqamaLock`.

## What it changes on your PC

With "Start with Windows" on, it adds itself to the programs that start when you sign in. It changes nothing else. The README explains how to remove it.
