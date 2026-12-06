#!/usr/bin/env bash
# Fetch every input of the C++ frame into DATA_DIR (default: the bulk directory).
# Provisional, D3 pilot. Downloads are data only; nothing from them is executed.
# Then run, from this directory:
#   python3 -I fetch_api_sources.py $DATA/raw joss platformio
#   python3 -I ../host/fetch_flathub.py $DATA/raw/flathub_appstream.json $DATA/raw/flathub_resolved.jsonl 6
#   (convert flathub_resolved.jsonl -> flathub_frame.jsonl and fetch kde_frame.jsonl:
#    see frames/cpp.md §2.2-2.3; the conversion snippets were run inline on 2026-12-06)
#   python3 -I build_frames.py $DATA $OUT/frames
#   python3 -I dependents.py $DATA $OUT/dependents.tsv
#   python3 -I union_frame.py $OUT/frames $OUT/union.tsv
#   python3 ../host/clickhouse.py "<host query in frames/host-level.md §2.1>" > $OUT/host_Cpp.tsv
#   python3 -I draw_pilot.py $OUT/union.tsv $OUT/dependents.tsv $OUT/frames $OUT/host_Cpp.tsv > ../../pilot-sample/cpp.csv
set -euo pipefail
DATA=${1:-/home/user/research-work/sampling-cpp/data}
mkdir -p "$DATA/raw"
cd "$DATA"
export GIT_LFS_SKIP_SMUDGE=1
for r in microsoft/vcpkg:vcpkg conan-io/conan-center-index:cci spack/spack-packages:spack-packages opengaming/osgameclones:osgameclones; do
  [ -d "${r#*:}" ] || git clone -q --depth 1 "https://github.com/${r%%:*}" "${r#*:}"
  echo "${r#*:} $(git -C "${r#*:}" rev-parse HEAD)"
done
cd raw
curl -sS -o brew_formula.json https://formulae.brew.sh/api/formula.json
curl -sS -o arduino_library_index.json https://downloads.arduino.cc/libraries/library_index.json
curl -sS -o ros_jazzy_distribution.yaml https://raw.githubusercontent.com/ros/rosdistro/master/jazzy/distribution.yaml
curl -sS -o awesome-cpp.md https://raw.githubusercontent.com/fffaraz/awesome-cpp/master/README.md
curl -sS -o debian_Sources.xz https://deb.debian.org/debian/dists/stable/main/source/Sources.xz
curl -sS -o flathub_appstream.json https://flathub.org/api/v2/appstream
curl -sS -o ios_apps.json https://raw.githubusercontent.com/dkhamsing/open-source-ios-apps/master/contents.json
curl -sS -o mac_apps.json https://raw.githubusercontent.com/serhii-londar/open-source-mac-os-apps/master/applications.json
curl -sS -o spi_packages.json https://raw.githubusercontent.com/SwiftPackageIndex/PackageList/main/packages.json
curl -sS -o ascl.json https://ascl.net/code/json
curl -sS -o rsd.json 'https://research-software-directory.org/api/v1/software?select=slug,brand_name,repository_url(url,languages)'
sha256sum ./* > SHA256SUMS
