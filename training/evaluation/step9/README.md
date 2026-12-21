# Step 9 release verification

ProductMind AI uses Qwen2.5 Expanded v3 and SmolLM2 Clean v2. See the [release manifest](../../../final_release.json) for pinned Hub revisions and SHA-256 checksums. Both repositories were downloaded publicly after publication. Each model loaded all 56 adapter tensors and answered the recycling location prompt with Cedar Hall, Room 12.

On the release Mac, both adapters reproduced the 36 previously accepted replies and the 12 targeted rechecks. The [96 recorded outputs](replay.json) are regression checks on familiar inputs. The comparison ignores model prefixes, source footers, and randomly assigned ticket IDs. This does not replace the [selection benchmark](../step8/README.md) or imply perfect accuracy on new requests.

To repeat the checks after setup, select the release adapters in the dashboard, run `python -m unittest discover -v`, then run `python training/verify_release.py`. With Docker Desktop, Chrome and Playwright installed, start `./docker-mac.sh` and run `python check_docker.py` in another terminal. Tickets created by these tests use temporary databases. The web image runs locally and sends model requests to the Mac worker.
