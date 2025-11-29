#!/bin/bash
# Build script for aws_free_tier MKP package
# Usage: ./build_aws_free_tier.sh [version] [options]
#
# Options:
#   --strip-comments    Remove Python comments from output
#   --author NAME       Set author name (default: $USER)
#   --git-url URL       Set download URL (default: from git config)
#   --ci                CI mode: enables --strip-comments, disables colors

set -e  # Exit on error

# Default values
PLUGIN_NAME="aws_free_tier"
PLUGIN_DIR="aws_free_tier"
PLUGIN_VERSION="1.0.0-dev"
STRIP_COMMENTS=false
AUTHOR="${USER}"
GIT_URL=""
CI_MODE=false

# Colors for output (can be disabled in CI mode)
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --strip-comments)
            STRIP_COMMENTS=true
            shift
            ;;
        --author)
            AUTHOR="$2"
            shift 2
            ;;
        --git-url)
            GIT_URL="$2"
            shift 2
            ;;
        --ci)
            CI_MODE=true
            STRIP_COMMENTS=true
            # Disable colors in CI mode
            RED=''
            GREEN=''
            YELLOW=''
            NC=''
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [version] [options]"
            echo ""
            echo "Options:"
            echo "  --strip-comments    Remove Python comments from output"
            echo "  --author NAME       Set author name (default: \$USER)"
            echo "  --git-url URL       Set download URL (default: from git config)"
            echo "  --ci                CI mode: enables --strip-comments, disables colors"
            echo "  --help, -h          Show this help message"
            exit 0
            ;;
        -*)
            echo "Unknown option: $1"
            exit 1
            ;;
        *)
            # Positional argument = version
            PLUGIN_VERSION="$1"
            shift
            ;;
    esac
done

# Append ~dev suffix for local builds (non-CI) if not already present
if [ "$CI_MODE" = false ] && [[ ! "$PLUGIN_VERSION" =~ ~dev$ ]]; then
    PLUGIN_VERSION="${PLUGIN_VERSION}~dev"
fi

echo -e "${GREEN}=== Building MKP Package ===${NC}"
echo -e "Plugin Name:    ${YELLOW}${PLUGIN_NAME}${NC}"
echo -e "Version:        ${YELLOW}${PLUGIN_VERSION}${NC}"
echo -e "Author:         ${YELLOW}${AUTHOR}${NC}"
echo -e "Strip Comments: ${YELLOW}${STRIP_COMMENTS}${NC}"
echo -e "CI Mode:        ${YELLOW}${CI_MODE}${NC}"
echo ""

# Check if plugin directory exists
if [ ! -d "${PLUGIN_DIR}" ]; then
    echo -e "${RED}ERROR: ${PLUGIN_DIR} directory not found!${NC}"
    echo "Please run this script from the repository root directory."
    exit 1
fi

# Clean up old build directory
echo -e "${GREEN}[1/7]${NC} Cleaning up old build directory..."
rm -rf mkp_build
mkdir -p mkp_build/plugin_content

# Copy plugin files
echo -e "${GREEN}[2/7]${NC} Copying plugin files..."
cp -R "${PLUGIN_DIR}" mkp_build/plugin_content/

# Strip comments (optional)
if [ "$STRIP_COMMENTS" = true ]; then
    echo -e "${GREEN}[3/7]${NC} Stripping comments from Python files..."
    find mkp_build/plugin_content/ -type f -name "*.py" -print0 | while IFS= read -r -d $'\0' file; do
        # Preserve shebang, remove other comments
        sed -i '/^#!.*$/!{ /^\s*#/d }' "$file"
    done
    echo "      Comments removed."
else
    echo -e "${GREEN}[3/7]${NC} Skipping comment removal (use --strip-comments to enable)."
fi

# Generate file list
echo -e "${GREEN}[4/7]${NC} Generating file list..."
PLUGIN_FILES=$(find "${PLUGIN_DIR}/" -type f | sed 's/^/"/;s/$/"/' | paste -sd,)

# Get git commit hash (if available)
if git rev-parse --git-dir > /dev/null 2>&1; then
    COMMIT_SHORT_SHA=$(git rev-parse --short HEAD)
    # Only get GIT_URL from git if not provided via --git-url
    if [ -z "$GIT_URL" ]; then
        GIT_URL=$(git config --get remote.origin.url || echo "local")
        # Convert SSH URL to HTTPS if needed (e.g. git@github.com:User/Repo.git -> https://github.com/User/Repo)
        GIT_URL=$(echo "$GIT_URL" | sed -E 's|^git@github.com:|https://github.com/|; s|\.git$||')
    fi
else
    COMMIT_SHORT_SHA="local"
    if [ -z "$GIT_URL" ]; then
        GIT_URL="local"
    fi
fi

# Set PACKAGED_BY based on mode
if [ "$CI_MODE" = true ]; then
    PACKAGED_BY="Github Actions at ref ${COMMIT_SHORT_SHA}"
else
    PACKAGED_BY="Built locally at ref ${COMMIT_SHORT_SHA}"
fi

# Create info file (Python-style)
echo -e "${GREEN}[5/7]${NC} Creating info and info.json files..."
cat <<EOF > mkp_build/info
{
  'author': '${AUTHOR}',
  'description': 'AWS Free Tier Monitoring Plugin - monitors AWS Free Tier usage and forecasts without API costs.',
  'download_url': '${GIT_URL}',
  'files': {'cmk_addons_plugins': [ ${PLUGIN_FILES} ] },
  'name': '${PLUGIN_NAME}',
  'title': 'AWS Free Tier Monitoring',
  'version': '${PLUGIN_VERSION}',
  'version.min_required': '2.4.0',
  'version.packaged': '${PACKAGED_BY}',
  'version.usable_until': None
}
EOF

# Create info.json file (JSON-style)
cat <<EOF > mkp_build/info.json
{
  "author": "${AUTHOR}",
  "description": "AWS Free Tier Monitoring Plugin - monitors AWS Free Tier usage and forecasts without API costs.",
  "download_url": "${GIT_URL}",
  "files": {"cmk_addons_plugins": [ ${PLUGIN_FILES} ] },
  "name": "${PLUGIN_NAME}",
  "title": "AWS Free Tier Monitoring",
  "version": "${PLUGIN_VERSION}",
  "version.min_required": "2.4.0",
  "version.packaged": "${PACKAGED_BY}",
  "version.usable_until": null
}
EOF

# Create internal tar
echo -e "${GREEN}[6/7]${NC} Creating internal tar archive..."
tar -cf mkp_build/cmk_addons_plugins.tar -C mkp_build/plugin_content "${PLUGIN_DIR}"

# Create final MKP package
MKP_FILENAME="${PLUGIN_NAME}-${PLUGIN_VERSION}.mkp"
echo -e "${GREEN}[7/7]${NC} Creating final MKP package..."
tar -czf "$MKP_FILENAME" -C mkp_build/ info info.json cmk_addons_plugins.tar

# Get file size
FILE_SIZE=$(du -h "$MKP_FILENAME" | cut -f1)

echo ""
echo -e "${GREEN}=== Build Complete! ===${NC}"
echo -e "Package: ${YELLOW}${MKP_FILENAME}${NC}"
echo -e "Size:    ${YELLOW}${FILE_SIZE}${NC}"

# Show installation instructions only for local builds
if [ "$CI_MODE" = false ]; then
    echo ""
    echo "To install in Checkmk:"
    echo "  1. Go to Setup → Extension Packages"
    echo "  2. Click 'Upload package'"
    echo "  3. Select ${MKP_FILENAME}"
    echo ""
    echo "Or via command line:"
    echo "  mkp install ${MKP_FILENAME}"
fi
echo ""

# Clean up build directory
rm -rf mkp_build
echo -e "${GREEN}Build directory cleaned.${NC}"

# Output filename for CI integration (last line, easy to capture)
if [ "$CI_MODE" = true ]; then
    echo ""
    echo "MKP_FILENAME=${MKP_FILENAME}"
fi
