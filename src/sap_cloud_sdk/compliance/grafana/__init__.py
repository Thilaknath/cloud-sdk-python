"""Grafana dashboard template resources.

Ships a dashboard JSON template using standard Grafana placeholders
(``${DS_PROMETHEUS}`` for the data source, ``${agent}`` for the agent
label). Import into Grafana manually or via provisioning; the SDK does
not manage Grafana state.
"""
