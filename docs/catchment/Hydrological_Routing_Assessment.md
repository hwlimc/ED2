# Catchment hydrology and routing assessment

The current four-site ED2 demonstration is an ecological area-fraction model under one polygon. The ED2.2 text initialization reader sets `cgrid%load_adjacency(ipy)=0` at `ED/src/io/ed_read_ed22_initial.f90:262` and invokes `calc_flow_routing` only when that flag is nonzero at line 1244. This run therefore does not establish a site-to-site stream network. ED2 polygon runoff and drainage are useful model fluxes, but they are not automatically outlet discharge.

The 1991 run reports 665.90 mm precipitation, 175.93 mm signed runoff, -1.57 mm signed drainage and -245.97 mm signed atmosphere-to-canopy vapor exchange after integrating polygon monthly mean rates. ED2 source comments define these rates in kg m-2 s-1. Their signed totals alone do not close a water budget because snow, soil, canopy and surface stores change, and the reported drainage sign needs pathway review. The independently generated synthetic discharge series is a water-conserving bucket example, not a validation target for ED2 runoff.

A future outlet comparison needs georeferenced subcatchment areas, soil and stand maps, an outlet and stream network, lateral transfer or an external routing model, travel-time parameters, and a common time basis. Area-weight site and polygon contributions once, then route with a storage-conserving scheme. Test on a synthetic unit hydrograph before using observed discharge. Select the Krycklan subcatchment and its outlet deliberately; the 68 km2 research catchment flow must not be treated as a 100 ha outlet observation.

No catchment hydrological calibration is claimed here. The next technical step is a model water stock inventory and source-backed sign check, followed by a routing prototype using explicit catchment geometry.
