## This script determine the incoming solar radiation based on geometry alone.  It does
## not account for atmospheric composition, cloudiness, sunspot variability, etc.
calc.cosz = function(doy=60,lat=25.7,lon=-80.2,utc.sec=0.){

  ## some constants
  pi2 <- 2*pi
  pio180 <- pi / 180.

  ## This is converts lat-lon (spherical) coordinates to x-y-z coordinates.
  wnx <- cos(pio180*lat)*cos(pio180*lon)
  wny <- cos(pio180*lat)*sin(pio180*lon)
  wnz <- sin(pio180*lat)

  ## Get solar declination.  This is an approximate function.
  t1 <- pi2 * doy / 366
  declin <- .322003-22.971*cos(t1)-.357898*cos(t1*2)-.14398*cos(t1*3)+3.94638*sin(t1)+.019334*sin(t1*2)+.05928*sin(t1*3)

  ## Calculate the time-dependence.
  t2 <- (279.134+.985647*doy)*pio180
  eqn.of.time <- 5.0323 - 100.976 * sin(t2) + 595.275*sin(t2*2)+3.6858 * sin(t2*3)-12.47*sin(t2*4)-430.847*cos(t2)+12.5024*cos(t2*2)+18.25*cos(t2*3)

  sun.longitude <- 180. - 360. * (utc.sec + eqn.of.time) / 86400.

  ## This is a unit vector defining the position of the sun.
  sunx <- cos(declin*pio180) * cos(sun.longitude * pio180)
  suny <- cos(declin*pio180) * sin(sun.longitude * pio180)
  sunz <- sin(declin*pio180)

  ## This is the dot product between the solar unit vector and your unit vector.
  cosz <- sunx*wnx + suny*wny + sunz*wnz

  return(max(0,cosz))
}

