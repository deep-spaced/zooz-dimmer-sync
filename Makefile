.PHONY: install test install-ha

install:
	poetry install

test:
	poetry run pytest tests/ -v

install-ha:
	@if [ -z "$(HA_CONFIG)" ]; then \
		echo "Usage: make install-ha HA_CONFIG=/path/to/homeassistant/config"; \
		exit 1; \
	fi
	cp -r custom_components/zooz_dimmer_sync "$(HA_CONFIG)/custom_components/"
	@echo "Installed. Restart Home Assistant to apply."