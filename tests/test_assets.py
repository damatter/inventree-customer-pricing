"""Packaging checks for directly served Part Pricing assets."""

from pathlib import Path

PACKAGE_ROOT = Path(__file__).parents[1] / "inventree_customer_pricing"


def test_stable_panel_bundle_is_packaged_outside_static_collection():
    panel = PACKAGE_ROOT / "assets" / "Panel.js"

    assert panel.is_file()
    assert "RenderCustomerPricingPluginPanel" in panel.read_text(encoding="utf-8")
    assert "RenderPartPricingDashboard" in panel.read_text(encoding="utf-8")
    assert not (PACKAGE_ROOT / "static").exists()


def test_entry_point_uses_direct_versioned_asset_url():
    source = (PACKAGE_ROOT / "core.py").read_text(encoding="utf-8")

    assert 'assets/Panel.js:{function_name}?v={self.VERSION}' in source
    assert "plugin_static_file" not in source
