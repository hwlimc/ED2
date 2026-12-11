par.beam.expext = -0.185
nir.beam.expext = -0.060
par2diff.sun = 0.4
nir2diff.sun = 0.6
wn85.06 = c(-1.1950, 0.4459, -0.0345)
wn85.11 = c(0.9, 0.7)
wn85.12 = c(0.88, 0.68)
cosz.min = cos(88.*pi/180.)
fvis.beam.def = 0.43
fnir.beam.def = 1 - fvis.beam.def
fvis.diff.def = 0.52
fnir.diff.def = 1 - fvis.diff.def
solar <- 1.3533e3
prefsea = 101325.

weissnorman = function(rshort, prss, cosz){
   if (cosz <= cosz.min) {
      rshort.diff  = rshort
      par.beam     = 0.0
      nir.beam     = 0.0
      par.diff     = fvis.diff.def * rshort.diff
      nir.diff     = fnir.diff.def * rshort.diff
   }else{
      secz      = 1. / cosz
      log10secz = log10(secz)

      par.beam.top = fvis.beam.def * solar
      nir.beam.top = fnir.beam.def * solar

      par.beam.pot = par.beam.top *
                   exp(par.beam.expext * (prss / prefsea) * secz) * cosz
      par.diff.pot = par2diff.sun * (par.beam.top - par.beam.pot) * cosz
      par.full.pot = par.beam.pot + par.diff.pot

      w10 = solar * 10 ** (wn85.06[1] + log10secz * 
                  (wn85.06[2] + wn85.06[3] * log10secz))

      nir.beam.pot = ( nir.beam.top *
                      exp(nir.beam.expext * (prss / prefsea) * secz) - w10 ) * 
                      cosz
      nir.diff.pot = nir2diff.sun * ( nir.beam.top - nir.beam.pot - w10 ) * 
                       cosz
      nir.full.pot = nir.beam.pot + nir.diff.pot

      ratio    = rshort / (par.full.pot + nir.full.pot)
      par.full = ratio * par.full.pot
      nir.full = ratio * nir.full.pot

      aux.par       = min(wn85.11[1], max(0., ratio))
      aux.nir       = min(wn85.12[1], max(0., ratio))
      fvis.beam.act = min(1., max(0., par.beam.pot *
                     (1. - ((wn85.11[1] - aux.par)/wn85.11[2]) ** 0.667) /
                      par.full.pot ) )
      fnir.beam.act = min(1., max(0., nir.beam.pot * 
                     (1. - ((wn85.12[1] - aux.nir)/wn85.12[2]) ** 0.667) /
                      nir.full.pot ) )
      fvis.diff.act = 1. - fvis.beam.act
      fnir.diff.act = 1. - fnir.beam.act

      par.beam    = fvis.beam.act * par.full
      par.diff    = fvis.diff.act * par.full
      nir.beam    = fnir.beam.act * nir.full
      nir.diff    = fnir.diff.act * nir.full
  }
  return(c(par.beam,par.diff,nir.beam,nir.diff))

}