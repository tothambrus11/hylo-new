"""Build platform of a Swift unit (decision D-009, reports/decisions.md): macOS whenever an
Apple-only framework import is found in its sources, whether or not it has a package manifest.

The import list follows the pilot probe (`sampling/scripts/host/swift_platform_probe.py`, regex of
Apple-only frameworks); here every .swift file is scanned, not a sample of 20.
"""
import os
import re

# Frameworks that exist only on Apple platforms (no Linux toolchain ships them).
APPLE_ONLY = {
    "UIKit", "AppKit", "Cocoa", "SwiftUI", "Combine", "WatchKit", "WidgetKit", "MapKit", "CoreLocation",
    "AVFoundation", "AVKit", "CoreData", "CoreGraphics", "CoreImage", "CoreML", "CoreText", "CoreAnimation",
    "QuartzCore", "Metal", "MetalKit", "SpriteKit", "SceneKit", "ARKit", "RealityKit", "GameKit", "GameplayKit",
    "HealthKit", "HomeKit", "StoreKit", "Photos", "PhotosUI", "SafariServices", "WebKit", "UserNotifications",
    "LocalAuthentication", "Security", "SystemConfiguration", "Darwin", "os", "OSLog", "IOKit", "CoreBluetooth",
    "CoreMotion", "Contacts", "ContactsUI", "EventKit", "EventKitUI", "MessageUI", "Messages", "PassKit",
    "AuthenticationServices", "CloudKit", "CryptoKit", "Accelerate", "NaturalLanguage", "Vision", "VisionKit",
    "Speech", "AudioToolbox", "CoreAudio", "CoreMedia", "CoreVideo", "MediaPlayer", "QuickLook", "PDFKit",
    "NotificationCenter", "Intents", "IntentsUI", "AppIntents", "ServiceManagement", "ScreenCaptureKit",
    "CoreSpotlight", "MobileCoreServices", "UniformTypeIdentifiers", "Network", "NetworkExtension",
    "ObjectiveC", "AppTrackingTransparency", "AdSupport", "CallKit", "PushKit", "ReplayKit", "Social",
    "Twitter", "iAd", "CarPlay", "ClockKit", "TVUIKit", "TVServices", "CoreHaptics", "Charts", "SwiftData",
    "MultipeerConnectivity", "ExternalAccessory", "CoreNFC", "FileProvider",
    "QuickLookThumbnailing", "LinkPresentation", "BackgroundTasks", "DeviceCheck", "CoreTelephony",
}
IMPORT_RE = re.compile(rb"^\s*(?:@\w+(?:\([^)]*\))?\s+)*import\s+(?:(?:struct|class|enum|protocol|func|var|let|typealias)\s+)?([A-Za-z_][\w]*)", re.M)


def imports_of(src):
    return [m.group(1).decode() for m in IMPORT_RE.finditer(src)]


def scan(repo):
    found = {}
    nfiles = 0
    has_manifest = os.path.exists(os.path.join(repo, "Package.swift"))
    xcode = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", ".build")]
        for d in dirs:
            if d.endswith(".xcodeproj") or d.endswith(".xcworkspace"):
                xcode.append(os.path.relpath(os.path.join(root, d), repo))
        for f in files:
            if not f.endswith(".swift"):
                continue
            nfiles += 1
            p = os.path.join(root, f)
            try:
                with open(p, "rb") as fh:
                    src = fh.read()
            except OSError:
                continue
            for imp in imports_of(src):
                if imp in APPLE_ONLY:
                    found.setdefault(imp, []).append(os.path.relpath(p, repo))
    needs_apple = bool(found) or (bool(xcode) and not has_manifest)
    return {"needs_apple_platform": needs_apple, "apple_imports": sorted(found),
            "apple_import_files": sum(len(v) for v in found.values()), "swift_files": nfiles,
            "has_package_manifest": has_manifest, "xcode_projects": sorted(xcode)[:20],
            "build_platform": "macos" if needs_apple else "linux",
            "rule": "D-009: macOS whenever an Apple-only import is found (or an Xcode project without Package.swift)"}
