#!/bin/bash
# Build SOCBox .deb package
set -e

VERSION=${1:-1.0.0}
PACKAGE="socbox"
BUILD_DIR="/tmp/socbox-build"
DIST_DIR="$(pwd)/dist"

echo "Building socbox_${VERSION}_all.deb..."

rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Create package structure
PKG="$BUILD_DIR/${PACKAGE}_${VERSION}_all"
mkdir -p "$PKG/DEBIAN"
mkdir -p "$PKG/usr/lib/socbox"
mkdir -p "$PKG/usr/bin"
mkdir -p "$PKG/usr/share/socbox/web/templates"
mkdir -p "$PKG/usr/share/socbox/web/static"
mkdir -p "$PKG/usr/share/socbox/dashboards"
mkdir -p "$PKG/usr/share/socbox/rules-default/linux"
mkdir -p "$PKG/usr/share/socbox/rules-default/network"
mkdir -p "$PKG/usr/share/socbox/rules-default/web"
mkdir -p "$PKG/etc/socbox"
mkdir -p "$PKG/etc/systemd/system"

# Copy application source
cp -r src/socbox "$PKG/usr/lib/socbox/"

# Copy web UI
cp -r web/templates/* "$PKG/usr/share/socbox/web/templates/"
[ -d web/static ] && cp -r web/static/* "$PKG/usr/share/socbox/web/static/" 2>/dev/null || true

# Copy dashboards
cp dashboards/*.json "$PKG/usr/share/socbox/dashboards/"

# Copy default rules
cp rules/linux/*.yml "$PKG/usr/share/socbox/rules-default/linux/" 2>/dev/null || true
cp rules/network/*.yml "$PKG/usr/share/socbox/rules-default/network/" 2>/dev/null || true
cp rules/web/*.yml "$PKG/usr/share/socbox/rules-default/web/" 2>/dev/null || true

# Copy config example
cp config/socbox.env "$PKG/usr/share/socbox/socbox.env.example"

# Copy systemd service
cp systemd/socbox.service "$PKG/etc/systemd/system/"

# Copy CLI tool
cp scripts/socboxctl "$PKG/usr/bin/socboxctl"
chmod +x "$PKG/usr/bin/socboxctl"

# Create server launcher
cat > "$PKG/usr/bin/socbox-server" << 'EOF'
#!/bin/bash
source /opt/socbox/venv/bin/activate
export PYTHONPATH=/usr/lib/socbox
exec python3 -m socbox.main "$@"
EOF
chmod +x "$PKG/usr/bin/socbox-server"

# Create DEBIAN/control
cat > "$PKG/DEBIAN/control" << EOF
Package: socbox
Version: $VERSION
Section: net
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-pip, python3-venv
Recommends: grafana
Maintainer: SOCBox Community <socbox@github.com>
Homepage: https://github.com/yourusername/socbox
Description: Unified Security Operations Center Platform
 SOCBox is a SIEM-like platform for unified log analysis,
 alert detection, rule management, and Grafana integration.
EOF

# Copy postinst
cp debian/postinst "$PKG/DEBIAN/postinst"
chmod 755 "$PKG/DEBIAN/postinst"

# Build package
mkdir -p "$DIST_DIR"
fakeroot dpkg-deb --build "$PKG" "$DIST_DIR/${PACKAGE}_${VERSION}_all.deb"

echo "✅ Built: $DIST_DIR/${PACKAGE}_${VERSION}_all.deb"
echo "Install with: sudo dpkg -i $DIST_DIR/${PACKAGE}_${VERSION}_all.deb"
