FROM pocketphysics-melonds:1.1
COPY artifact.zip /tmp/melonDS.AppImage
RUN echo '12c4dd670bd5d8d8e505171a2d927ba21a640c73f66db11969cd17a2174311f4  /tmp/melonDS.AppImage' | sha256sum -c - \
    && chmod +x /tmp/melonDS.AppImage \
    && cd /tmp && ./melonDS.AppImage --appimage-extract >/dev/null \
    && cp /opt/melonds/benchmark-config.toml /tmp/squashfs-root/benchmark-config.toml \
    && mkdir -p /tmp/squashfs-root/usr/bin/portable \
    && rm -rf /opt/melonds /tmp/melonDS.AppImage \
    && mv /tmp/squashfs-root /opt/melonds
