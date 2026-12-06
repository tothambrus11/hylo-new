"""Build platform of a Swift unit (decision D-009, reports/decisions.md): macOS whenever an
Apple-only framework import is found in its sources, whether or not it has a package manifest.
Frozen with D-023: conditional compilation is honoured -- an import inside a branch of `#if` whose
condition (or the condition of an earlier branch of the same `#if`, for `#elseif`/`#else`) tests
`canImport(...)`, `os(...)`, `targetEnvironment(...)` or `arch(...)` is platform-guarded and does not
by itself send a unit to macOS.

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


PLATFORM_COND = re.compile(rb"\b(canImport|os|targetEnvironment|arch)\s*\(")
DIRECTIVE_RE = re.compile(rb"^[ \t]*#(if|elseif|else|endif)\b(.*)$", re.M)


def imports_of(src):
    return [m.group(1).decode() for m in IMPORT_RE.finditer(src)]


def imports_with_guard(src):
    """-> [(module, guarded)]: guarded when an enclosing `#if` branch tests the platform."""
    events = [(m.start(), "dir", m) for m in DIRECTIVE_RE.finditer(src)]
    events += [(m.start(), "imp", m) for m in IMPORT_RE.finditer(src)]
    events.sort(key=lambda x: x[0])
    stack = []      # per open #if: True when any branch condition so far tests the platform
    out = []
    for _, kind, m in events:
        if kind == "dir":
            kw, rest = m.group(1), m.group(2)
            if kw == b"if":
                stack.append(bool(PLATFORM_COND.search(rest)))
            elif kw == b"elseif" and stack:
                stack[-1] = stack[-1] or bool(PLATFORM_COND.search(rest))
            elif kw == b"endif" and stack:
                stack.pop()
            # #else keeps the guard of its #if
        else:
            out.append((m.group(1).decode(), any(stack)))
    return out


def scan(repo):
    found = {}
    guarded = {}
    nfiles = 0
    has_manifest = os.path.exists(os.path.join(repo, "Package.swift"))
    xcode = []
    manifests = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", ".build")]
        if "Package.swift" in files and "/.build/" not in root and "checkouts" not in root.split(os.sep):
            manifests.append(os.path.relpath(os.path.join(root, "Package.swift"), repo).replace(os.sep, "/"))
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
            for imp, g in imports_with_guard(src):
                if imp in APPLE_ONLY:
                    (guarded if g else found).setdefault(imp, []).append(os.path.relpath(p, repo))
    # D-023: manifests are searched below the repository root too
    manifests.sort(key=lambda m: (m.count("/"), m))
    has_any_manifest = has_manifest or bool(manifests)
    needs_apple = bool(found) or (bool(xcode) and not has_any_manifest)
    return {"needs_apple_platform": needs_apple, "apple_imports": sorted(found),
            "apple_import_files": sum(len(v) for v in found.values()), "swift_files": nfiles,
            "guarded_apple_imports": sorted(guarded),
            "has_package_manifest": has_manifest, "manifests": manifests[:10], "xcode_projects": sorted(xcode)[:20],
            "build_platform": "macos" if needs_apple else "linux",
            "rule": "D-009/D-023: macOS whenever an Apple-only import outside platform-guarded #if branches is found "
                    "(or an Xcode project without Package.swift)"}
