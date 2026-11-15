#!/usr/bin/env bash
# Measurement-kit tests: the drift tracker and the microphone calibration. Needs python3 with numpy and scipy. No hardware, no recordings.
set -e
cd "$(dirname "$0")"
export ROOMTONE_LAYOUT=/nonexistent/layout.yml   # tests never read the real layout file; the ones that need a layout set their own
python3 test_drift.py
python3 test_miccal.py
python3 test_realscene.py
python3 test_layout_golden.py
python3 test_layout_sim.py
python3 test_layout_sync.py
for t in test_autocal_ir test_autocal_stimulus test_autocal_eqfit test_autocal_sim test_autocal_analysis test_autocal_cli; do python3 $t.py; done   # the analysis test takes about 2 minutes
bash -n ../scripts/rec.sh ../scripts/autocal ../scripts/tone-test.sh ../tools/bartest/play-bar.sh ../tools/bartest/probe-hdmi.sh ../tools/subtest/phone-to-wav.sh && echo "PASS shell syntax"
python3 test_autocal_web.py
python3 test_ctld.py
python3 test_ctld_layout.py
python3 test_resource_log.py
bash test_autocal_wrapper.sh
if python3 -c "import lupa" 2>/dev/null; then python3 test_theater_status.py; else echo "SKIP overlay tests (pip install lupa)"; fi
bash -n ../gui/install-ctld.sh ../overlay/install-theater-status.sh && echo "PASS shell syntax (gui, overlay)"
