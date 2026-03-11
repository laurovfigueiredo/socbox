#!/bin/bash
# Setup APT repository on GitHub Pages (gh-pages branch)
# Run this ONCE to initialize the repo structure
# Then GitHub Actions will maintain it automatically

set -e

echo "Setting up SOCBox APT repository..."

# Create the apt repo structure
mkdir -p pool/main/s/socbox
mkdir -p dists/stable/main/binary-amd64
mkdir -p dists/stable/main/binary-all

# Create Release file
cat > dists/stable/Release << 'EOF'
Origin: SOCBox
Label: SOCBox
Suite: stable
Codename: stable
Version: 1.0
Architectures: amd64 all
Components: main
Description: SOCBox Security Operations Center APT Repository
EOF

# Create initial empty Packages file
touch dists/stable/main/binary-amd64/Packages
gzip -k dists/stable/main/binary-amd64/Packages

# Create index page
cat > index.html << 'EOF'
<!DOCTYPE html>
<html>
<head><title>SOCBox APT Repository</title></head>
<body style="font-family:monospace;background:#0a0e1a;color:#e2e8f0;padding:2rem">
<h1 style="color:#00d4ff">SOCBox APT Repository</h1>
<p>Add this repository to your system:</p>
<pre style="background:#111827;padding:1rem;border-radius:8px">
# Add GPG key
curl -fsSL https://YOURUSERNAME.github.io/socbox/gpg.key | sudo gpg --dearmor -o /etc/apt/trusted.gpg.d/socbox.gpg

# Add repository
echo "deb https://YOURUSERNAME.github.io/socbox stable main" | sudo tee /etc/apt/sources.list.d/socbox.list

# Install
sudo apt update && sudo apt install socbox
</pre>
</body>
</html>
EOF

echo "✅ APT repository structure created"
echo ""
echo "Next steps:"
echo "1. Push this to the 'gh-pages' branch"
echo "2. Update YOURUSERNAME in index.html and README.md"
echo "3. Add the .deb packages to pool/main/s/socbox/"
echo "4. Run: dpkg-scanpackages pool/main/ > dists/stable/main/binary-amd64/Packages"
