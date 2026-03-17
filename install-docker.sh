#!/bin/bash

################################################################################
# Docker Installation Script for Ubuntu 20.04+
# 
# This script automatically installs Docker Engine on Ubuntu systems.
# It is idempotent and safe to run multiple times.
#
# Usage: bash install-docker.sh
#        sudo bash install-docker.sh (if using sudo is preferred)
#
# Target OS: Ubuntu 20.04, 22.04, 24.04+
################################################################################

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
DOCKER_INSTALLED=false
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

################################################################################
# Helper Functions
################################################################################

print_header() {
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
}

print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_info() {
    echo -e "${YELLOW}ℹ${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_step() {
    echo -e "\n${BLUE}→${NC} $1"
}

require_sudo() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script requires sudo privileges"
        echo "Please run with sudo or grant sudo access"
        exit 1
    fi
}

check_os() {
    if [[ ! -f /etc/os-release ]]; then
        print_error "Cannot determine OS"
        exit 1
    fi
    
    . /etc/os-release
    
    if [[ "$ID" != "ubuntu" ]]; then
        print_error "This script is designed for Ubuntu. Detected OS: $ID"
        exit 1
    fi
    
    # Check Ubuntu version (20.04+)
    VERSION_ID="${VERSION_ID%.*}"  # Get major version (e.g., "20" from "20.04")
    if [[ "$VERSION_ID" -lt 20 ]]; then
        print_error "Ubuntu 20.04 or later is required. Detected: $VERSION_ID.x"
        exit 1
    fi
    
    print_status "Ubuntu $VERSION_ID detected"
}

is_docker_installed() {
    if command -v docker &> /dev/null; then
        DOCKER_INSTALLED=true
        return 0
    fi
    return 1
}

################################################################################
# Installation Steps
################################################################################

step_check_existing() {
    print_step "Checking for existing Docker installation"
    
    if is_docker_installed; then
        DOCKER_VERSION=$(docker --version)
        print_info "Docker is already installed: $DOCKER_VERSION"
        return 1  # Signal to skip installation
    fi
    
    print_info "Docker not found, proceeding with installation"
    return 0
}

step_update_packages() {
    print_step "Updating system packages"
    
    apt-get update > /dev/null 2>&1
    DEBIAN_FRONTEND=noninteractive apt-get upgrade -y > /dev/null 2>&1
    
    print_status "System packages updated"
}

step_install_dependencies() {
    print_step "Installing required dependencies"
    
    DEPENDENCIES=(
        "ca-certificates"
        "curl"
        "gnupg"
        "lsb-release"
    )
    
    for dep in "${DEPENDENCIES[@]}"; do
        if dpkg -l | grep -q "^ii  $dep"; then
            print_info "$dep already installed"
        else
            print_info "Installing $dep..."
            apt-get install -y "$dep" > /dev/null 2>&1
            print_status "$dep installed"
        fi
    done
}

step_add_gpg_key() {
    print_step "Adding Docker's official GPG key"
    
    # Create directory if it doesn't exist
    mkdir -p /etc/apt/keyrings
    
    # Remove old key if it exists
    if [[ -f /etc/apt/keyrings/docker.gpg ]]; then
        print_info "Docker GPG key already exists, skipping"
        return 0
    fi
    
    # Download and add GPG key
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
        gpg --dearmor -o /etc/apt/keyrings/docker.gpg 2>/dev/null
    
    # Set proper permissions
    chmod a+r /etc/apt/keyrings/docker.gpg
    
    print_status "Docker GPG key added"
}

step_add_repository() {
    print_step "Adding Docker's official APT repository"
    
    # Get Ubuntu version codename
    UBUNTU_CODENAME=$(lsb_release -cs)
    
    # Check if repository is already added
    if [[ -f /etc/apt/sources.list.d/docker.list ]]; then
        if grep -q "download.docker.com" /etc/apt/sources.list.d/docker.list; then
            print_info "Docker repository already added, skipping"
            return 0
        fi
    fi
    
    # Add Docker repository
    echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
        $UBUNTU_CODENAME stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    print_status "Docker repository added ($UBUNTU_CODENAME)"
}

step_update_apt() {
    print_step "Updating APT cache"
    
    apt-get update > /dev/null 2>&1
    
    print_status "APT cache updated"
}

step_install_docker() {
    print_step "Installing Docker Engine and components"
    
    PACKAGES=(
        "docker-ce"
        "docker-ce-cli"
        "containerd.io"
        "docker-buildx-plugin"
        "docker-compose-plugin"
    )
    
    # Install all packages at once
    apt-get install -y "${PACKAGES[@]}" > /dev/null 2>&1
    
    print_status "Docker Engine and components installed"
}

step_enable_service() {
    print_step "Enabling Docker service"
    
    # Enable Docker to start on boot
    systemctl enable docker > /dev/null 2>&1
    
    # Start Docker service
    if ! systemctl is-active --quiet docker; then
        systemctl start docker > /dev/null 2>&1
        print_status "Docker service started"
    else
        print_info "Docker service already running"
    fi
    
    print_status "Docker service enabled for auto-start"
}

step_add_user_to_group() {
    print_step "Adding current user to docker group"
    
    # Get current user (the one who ran sudo)
    if [[ -n "$SUDO_USER" ]]; then
        CURRENT_USER="$SUDO_USER"
    else
        CURRENT_USER="$(whoami)"
    fi
    
    # Check if user already in group
    if id -nG "$CURRENT_USER" | grep -qw docker; then
        print_info "User '$CURRENT_USER' already in docker group"
    else
        # Create docker group if it doesn't exist
        if ! getent group docker > /dev/null; then
            groupadd docker > /dev/null 2>&1
            print_info "Docker group created"
        fi
        
        # Add user to docker group
        usermod -aG docker "$CURRENT_USER" > /dev/null 2>&1
        print_status "User '$CURRENT_USER' added to docker group"
        print_info "Note: You may need to log out and log back in for group changes to take effect"
    fi
}

step_verify_installation() {
    print_step "Verifying Docker installation"
    
    # Wait a moment for service to stabilize
    sleep 2
    
    # Check if docker command works
    if ! command -v docker &> /dev/null; then
        print_error "Docker command not found after installation"
        exit 1
    fi
    
    # Get Docker version
    DOCKER_VERSION=$(docker --version)
    print_status "Docker version: $DOCKER_VERSION"
    
    # Try to run docker info (may fail due to permissions)
    if docker info > /dev/null 2>&1; then
        print_status "Docker daemon is responsive"
    else
        print_info "Docker daemon check requires group membership update (see note above)"
    fi
    
    DOCKER_INSTALLED=true
    print_status "Installation verified successfully"
}

################################################################################
# Main Installation Flow
################################################################################

main() {
    print_header "Docker Installation Script"
    print_info "Target OS: Ubuntu 20.04+"
    print_info "This script is idempotent (safe to run multiple times)"
    
    # Check OS compatibility
    check_os
    
    # Check if running with proper privileges
    require_sudo
    
    # Check if Docker is already installed
    if ! step_check_existing; then
        print_info "Docker is already installed, no action needed"
        exit 0
    fi
    
    print_info "Starting Docker installation..."
    
    # Run installation steps
    step_update_packages
    step_install_dependencies
    step_add_gpg_key
    step_add_repository
    step_update_apt
    step_install_docker
    step_enable_service
    step_add_user_to_group
    step_verify_installation
    
    # Print summary
    print_header "Installation Complete ✓"
    
    echo -e "${GREEN}Docker has been successfully installed!${NC}\n"
    
    echo "Next steps:"
    echo "1. Log out and log back in (for group membership changes)"
    echo "2. Verify installation: docker run hello-world"
    echo "3. Check Docker version: docker --version"
    echo "4. Check Docker Compose: docker compose version"
    echo ""
    echo "Useful Docker commands:"
    echo "  • docker ps              - List running containers"
    echo "  • docker images          - List Docker images"
    echo "  • docker --version       - Show Docker version"
    echo "  • docker compose version - Show Docker Compose version"
    echo ""
    
    print_status "Docker installation script completed successfully"
}

################################################################################
# Cleanup (on exit)
################################################################################

cleanup() {
    EXIT_CODE=$?
    
    if [[ $EXIT_CODE -ne 0 ]]; then
        print_header "Installation Failed"
        print_error "The installation did not complete successfully"
        print_info "Exit code: $EXIT_CODE"
        echo ""
        echo "Please check the error messages above and try again."
    fi
    
    exit $EXIT_CODE
}

trap cleanup EXIT

################################################################################
# Script Entry Point
################################################################################

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
