Name: downlink
Version: 1.0.1
Release: 1
Summary: Desktop video and audio downloader
License: LicenseRef-All-Rights-Reserved
URL: https://github.com/thegreatkashif/downlink
Source0: Downlink.py
Source1: fedora_tools.py
Source2: downlink.desktop
ExclusiveArch: x86_64
Requires: python3 >= 3.10
Requires: python3-tkinter
Requires: python-pip-wheel
Requires: nodejs >= 22
Requires: xdg-utils
Requires: ca-certificates

%description
Tkinter desktop application for saving YouTube videos and audio.

%install
install -Dm644 %{SOURCE0} %{buildroot}%{_datadir}/downlink/Downlink.py
install -Dm644 %{SOURCE1} %{buildroot}%{_datadir}/downlink/fedora_tools.py
install -Dm644 %{SOURCE2} %{buildroot}%{_datadir}/applications/downlink.desktop
mkdir -p %{buildroot}%{_bindir}
printf '#!/bin/sh\nexec /usr/bin/python3 -E -s /usr/share/downlink/Downlink.py "$@"\n' > %{buildroot}%{_bindir}/downlink
chmod 755 %{buildroot}%{_bindir}/downlink

%files
%{_bindir}/downlink
%{_datadir}/downlink
%{_datadir}/applications/downlink.desktop
