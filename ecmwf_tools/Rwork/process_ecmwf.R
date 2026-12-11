rm(list=ls())

## Set working directory.
setwd("/home/hlim/ed2-legacy/ed_driver/Hyungwoo_Spruce/")

fpref="ecmwf/"

## Libraries: if installation is needed, try install.packages('ncdf4'), etc.
## Library needed to read input.
library('ncdf4')
## Library needed to write output.
library('rhdf5')

## Auxiliary functions
source("/home/hlim/ed2-legacy/ed2-forcing/Rwork/thermlib.R")
source("/home/hlim/ed2-legacy/ed2-forcing/Rwork/cosz.R")
source("/home/hlim/ed2-legacy/ed2-forcing/Rwork/WeissNormanModel.R")

## Process year.
for (i in 2011:2015){
iyear = i

for(im in 1:12){
  cm = im
  if(im < 10)cm = paste('0',im,sep='')

  ## Open input file.
  nc = nc_open(paste(fpref,"strd_",iyear,"-",cm,".nc",sep=""))

  ## Get the latitudes and longitudes.
  lons = nc$dim$long$vals
  lats = nc$dim$lat$vals

  ## Determine grid size
  nlons=length(lons)
  nlats=length(lats)

  ## Make 2D arrays of lats and lons
  lon.2d = array(rep(0,nlons*nlats),dim=c(nlons,nlats))
  lat.2d = array(rep(0,nlons*nlats),dim=c(nlons,nlats))
  for(ilon in 1:nlons){
    for(ilat in 1:nlats){
      lon.2d[ilon,ilat] = lons[ilon]
      lat.2d[ilon,ilat] = lats[ilat]
    }
  }

  ## Downward longwave radiation at the surface. This has
  ## the name "strd" in the input file.
  myvar = nc$var$strd  ## accesses the variable with all metadata
  strd = ncvar_get(nc,myvar) ## extracts only the values of the variable

  nc_close(nc)

  ## Downward shortwave radiation at the surface.
  nc = nc_open(paste(fpref,"ssrd_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$ssrd  ## accesses the variable with all metadata
  ssrd = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## Precipitation (m)
  nc = nc_open(paste(fpref,"tp_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$tp  ## accesses the variable with all metadata
  tp = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## Pressure
  nc = nc_open(paste(fpref,"sp_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$sp  ## accesses the variable with all metadata
  sp = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## Dewpoint
  nc = nc_open(paste(fpref,"d2m_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$d2m  ## accesses the variable with all metadata
  d2m = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## Temperature
  nc = nc_open(paste(fpref,"t2m_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$t2m  ## accesses the variable with all metadata
  t2m = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## U10
  nc = nc_open(paste(fpref,"u10_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$u10  ## accesses the variable with all metadata
  u10 = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## V10
  nc = nc_open(paste(fpref,"v10_",iyear,"-",cm,".nc",sep=""))
  myvar = nc$var$v10  ## accesses the variable with all metadata
  v10 = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  ## Get number of times.
  ntimes = length(strd)
  ndays = ntimes / 24

## This variable is accumulated in J/m2 over a day, so I need to unpack
## hourly values and convert to rates (W/m2).
## Similarly, for precipitation, it is given as the accumulation in m
## over the course of the day. Need to convert to hourly rates, kg/m2/s.
  strd.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  ssrd.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  tp.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  for(ilon in 1:nlons){
    for(ilat in 1:nlats){
      ## Set a counter
      itime = 1
      ## Loop over all days but the last. The last hour of the last day
      ## is in the next file.
      for(iday in 1:(ndays-1)){  
        ## Fill the first hour of each day (differenced from zero)
        strd.rt[itime,ilat,ilon] = strd[itime+1]
        ssrd.rt[itime,ilat,ilon] = ssrd[itime+1]
        tp.rt[itime,ilat,ilon] = tp[itime+1]
        ## Increment counter
        itime = itime + 1
        ## Loop over remaining hours
        for(ihour in 2:24){
          ## Take difference because it is an accumulation.
          strd.rt[itime,ilat,ilon] = strd[itime+1]-strd[itime]
          ssrd.rt[itime,ilat,ilon] = ssrd[itime+1]-ssrd[itime]
          tp.rt[itime,ilat,ilon] = tp[itime+1]-tp[itime]
          itime = itime + 1
        }
      }
      ## Do the last day. Last hour gets filled with accumulation until
      ## we read in next file.
      strd.rt[itime,ilat,ilon] = strd[itime+1]
      ssrd.rt[itime,ilat,ilon] = ssrd[itime+1]
      tp.rt[itime,ilat,ilon] = tp[itime+1]
      itime = itime + 1
      for(ihour in 2:23){
        strd.rt[itime,ilat,ilon] = strd[itime+1]-strd[itime]
        ssrd.rt[itime,ilat,ilon] = ssrd[itime+1]-ssrd[itime]
        tp.rt[itime,ilat,ilon] = tp[itime+1]- tp[itime]
        itime = itime + 1
      }
      strd.rt[itime,ilat,ilon] = -strd[itime]    
      ssrd.rt[itime,ilat,ilon] = -ssrd[itime]    
      tp.rt[itime,ilat,ilon] = -tp[itime]    
    }
  }

  ## Do conversions
  sh = array(rep(0,nlons*nlats*ntimes),dim=c(nlons,nlats,ntimes))
  wspeed = array(rep(0,nlons*nlats*ntimes),dim=c(nlons,nlats,ntimes))
  for(ilon in 1:nlons){
    for(ilat in 1:nlats){
      for(itime in 1:ntimes){
        sh[ilon,ilat,itime] = calc.sh(d2m[itime], sp[itime])
        wspeed[ilon,ilat,itime] = sqrt(u10[itime]**2+v10[itime]**2)
      }
    }
  }

  ## Define other variables at midpoints of each hour.
  sp.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  sh.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  t2m.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  wspeed.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  v10.rt = array(rep(0,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  for(ilon in 1:nlons){
    for(ilat in 1:nlats){
      ## Loop over all hours but the last. The last hour of the last day
      ## is in the next file.
      for(itime in 1:(ntimes-1)){  
        sp.rt[itime,ilat,ilon] = 0.5 * (sp[itime] + sp[itime+1])
        sh.rt[itime,ilat,ilon] = 0.5 * (sh[itime] + sh[itime+1])
        t2m.rt[itime,ilat,ilon] = 0.5 * (t2m[itime] + t2m[itime+1])
        wspeed.rt[itime,ilat,ilon] = 0.5 * (wspeed[ilon,ilat,itime] + wspeed[ilon,ilat,itime+1])
      }
      sp.rt[ntimes,ilat,ilon] = 0.5 * sp[ntimes]
      sh.rt[ntimes,ilat,ilon] = 0.5 * sh[ntimes]
      t2m.rt[ntimes,ilat,ilon] = 0.5 * t2m[ntimes]
      wspeed.rt[ntimes,ilat,ilon] = 0.5 * wspeed[ilon,ilat,ntimes]
    }
  }

  cm2 = im+1
  iy2 = iyear
  if(cm2 < 10)cm2 = paste('0',im+1,sep='')
  if(cm2 == 13){
    cm2 = '01'
    iy2 = iyear+1
  }

  ## Now get the first time from the next file, so that we can complete this month.
  nc = nc_open(paste(fpref,"strd_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$strd  ## accesses the variable with all metadata
  strd = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  nc = nc_open(paste(fpref,"ssrd_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$ssrd  ## accesses the variable with all metadata
  ssrd = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  nc = nc_open(paste(fpref,"tp_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$tp  ## accesses the variable with all metadata
  tp = ncvar_get(nc,myvar) ## extracts only the values of the variable
  nc_close(nc)

  nc = nc_open(paste(fpref,"sp_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$sp
  sp = ncvar_get(nc,myvar)
  nc_close(nc)

  nc = nc_open(paste(fpref,"d2m_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$d2m
  d2m = ncvar_get(nc,myvar)
  nc_close(nc)

  nc = nc_open(paste(fpref,"t2m_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$t2m
  t2m = ncvar_get(nc,myvar)
  nc_close(nc)

  nc = nc_open(paste(fpref,"u10_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$u10
  u10 = ncvar_get(nc,myvar)
  nc_close(nc)

  nc = nc_open(paste(fpref,"v10_",iy2,"-",cm2,".nc",sep=""))
  myvar = nc$var$v10
  v10 = ncvar_get(nc,myvar)
  nc_close(nc)

  for(ilon in 1:nlons){
    for(ilat in 1:nlats){
      strd.rt[ntimes,ilat,ilon] = strd.rt[ntimes,ilat,ilon] + strd[1]
      ssrd.rt[ntimes,ilat,ilon] = ssrd.rt[ntimes,ilat,ilon] + ssrd[1] 
      tp.rt[ntimes,ilat,ilon] = tp.rt[ntimes,ilat,ilon] + tp[1] 
      sp.rt[ntimes,ilat,ilon] = sp.rt[ntimes,ilat,ilon] + 0.5 * sp[1]
      sh.rt[ntimes,ilat,ilon] = sh.rt[ntimes,ilat,ilon] + 0.5 * 
                   calc.sh(d2m[1],sp[1])
      t2m.rt[ntimes,ilat,ilon] = t2m.rt[ntimes,ilat,ilon] + 0.5 * t2m[1]
      wspeed.rt[ntimes,ilat,ilon] = wspeed.rt[ntimes,ilat,ilon] + 0.5 * 
           sqrt(u10[1]**2 + v10[1]**2)
    }
  }

  ## Divide by the time increment (3600 sec) to turn into rate.
  strd.rt = strd.rt / 3600.
  ssrd.rt = ssrd.rt / 3600.
  tp.rt = tp.rt / 3600. * 1000.

  ## Time to decompose solar radiation into four components.

  ## Set up arrays for decomposed radiation
  nbdsf.rt = array(rep(NA,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  nddsf.rt = array(rep(NA,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  vbdsf.rt = array(rep(NA,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  vddsf.rt = array(rep(NA,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))
  ## Go through the loop
  for(ilon in 1:nlons){
    for(ilat in 1:nlats){
      itime = 1
      for(iday in 1:ndays){
        for(ihour in 1:24){
          cosz = calc.cosz(iday,lat.2d[ilon,ilat],lon.2d[ilon,ilat],
                         3600*(1.0*ihour-0.5))
          if(!is.na(ssrd.rt[itime,ilat,ilon])){
            radvec = weissnorman(max(0.,ssrd.rt[itime,ilat,ilon]),
                          sp.rt[itime,ilat,ilon],cosz)
            vbdsf.rt[itime,ilat,ilon] = radvec[1] 
            vddsf.rt[itime,ilat,ilon] = radvec[2] 
            nbdsf.rt[itime,ilat,ilon] = radvec[3] 
            nddsf.rt[itime,ilat,ilon] = radvec[4] 
          }
          itime = itime + 1
        }
      }
    }
  }

  ## Fill hgt. Need to think more carefully about how model uses this variable.
  ## At the moment, I think the solution is to go into the code and 
  ## set rk4site%geoht = max veg hite + 10. So the value defined here
  ## won't even be used.
  hgt.rt = array(rep(150,nlons*nlats*ntimes),dim=c(ntimes,nlats,nlons))

  ## Write to file. Just need to write it into monthly files
  ## instead of yearly files.
  mname = c('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')

  strd.rt = replace(strd.rt,is.na(strd.rt),-99999)
  nbdsf.rt = replace(nbdsf.rt,is.na(nbdsf.rt),-99999)
  nddsf.rt = replace(nddsf.rt,is.na(nddsf.rt),-99999)
  vbdsf.rt = replace(vbdsf.rt,is.na(vbdsf.rt),-99999)
  vddsf.rt = replace(vddsf.rt,is.na(vddsf.rt),-99999)
  wspeed.rt = replace(wspeed.rt,is.na(wspeed.rt),-99999)
  v10.rt = replace(v10.rt,is.na(v10.rt),-99999)
  tp.rt = replace(tp.rt,is.na(tp.rt),-99999)
  sp.rt = replace(sp.rt,is.na(sp.rt),-99999)
  sh.rt = replace(sh.rt,is.na(sh.rt),-99999)
  t2m.rt = replace(t2m.rt,is.na(t2m.rt),-99999)


#  fname=paste('ed_driver/OK/OK_MET_',iyear,mname[im],'.h5',sep='')
#  fname=paste('ed_driver/KM/KM_MET_',iyear,mname[im],'.h5',sep='')
  fname=paste('BORSOU_MET_',iyear,mname[im],'.h5',sep='')
  h5createFile(fname)
  h5write(t(lon.2d),fname,'lon')
  h5write(t(lat.2d),fname,'lat')
  h5write(strd.rt,fname,'dlwrf')
  h5write(hgt.rt,fname,'hgt')
  h5write(nbdsf.rt,fname,'nbdsf')
  h5write(nddsf.rt,fname,'nddsf')
  h5write(vbdsf.rt,fname,'vbdsf')
  h5write(vddsf.rt,fname,'vddsf')
  h5write(wspeed.rt,fname,'ugrd')
  h5write(v10.rt,fname,'vgrd')
  h5write(tp.rt,fname,'prate')
  h5write(sp.rt,fname,'pres')
  h5write(sh.rt,fname,'sh')
  h5write(t2m.rt,fname,'tmp')
}

}
