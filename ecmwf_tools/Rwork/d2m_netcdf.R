# install.packages('ncdf4')
library('ncdf4')
setwd('/Users/hyli0001/git/ed2-legacy/ed2-forcing')
d2m<-nc_open('d2m_2011_01.nc')

attributes(d2m$dim)$names
d2m$nvars
d2m$ndims
ncvar_get(d2m,attributes(d2m$dim)$names[2])
ncvar_get(d2m,attributes(d2m$dim)$names[3])

attributes(d2m$var)
ncvar_get(d2m,attributes(d2m$var)$names[3])


length(ncvar_get(d2m,attributes(d2m$dim)$names[1]))
ncvar_get(d2m,attributes(d2m$dim)$names[2])
ncvar_get(d2m,attributes(d2m$dim)$names[3])

par(mfrow=c(3,1))
plot(ncvar_get(d2m,attributes(d2m$var)$names[3])-276~as.POSIXct(ncvar_get(d2m,attributes(d2m$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Dew point at 2 m (°C)",xlab='')

points(ncvar_get(d2m,attributes(d2m$var)$names[3])-276~as.POSIXct(ncvar_get(d2m,attributes(d2m$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Dew point at 2 m (°C)",xlab='',col=2)

d2tm<-nc_open('d2m_2t_lai_hv_2011_01.nc')
attributes(d2tm$dim)$names
d2tm$nvars
d2tm$ndims
ncvar_get(d2tm,attributes(d2tm$dim)$names[2])
ncvar_get(d2tm,attributes(d2tm$dim)$names[3])

attributes(d2tm$var)
ncvar_get(d2tm,attributes(d2tm$var)$names[5])


plot(ncvar_get(d2tm,attributes(d2tm$var)$names[3])-276~as.POSIXct(ncvar_get(d2tm,attributes(d2tm$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Temperature at 2 m (°C)",ylim=c(-15,15),xlab='')
points(ncvar_get(d2tm,attributes(d2tm$var)$names[4])-276~as.POSIXct(ncvar_get(d2tm,attributes(d2tm$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Air Temp at 2 m (°C)",col=4)
plot(ncvar_get(d2tm,attributes(d2tm$var)$names[5])~as.POSIXct(ncvar_get(d2tm,attributes(d2tm$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="LAI (higher vegetated)",ylim=c(1,2),xlab='',col=3)



setwd('/Users/hyli0001/Desktop')
d2m1<-nc_open('d2m_2011_01.nc')
d2m16<-nc_open('d2m_2011_01_06.nc')
attributes(d2m1$dim)$names
d2m1$nvars
d2m1$ndims
ncvar_get(d2m1,attributes(d2m1$dim)$names[2])
ncvar_get(d2m1,attributes(d2m1$dim)$names[3])

attributes(d2m1$var)
length(ncvar_get(d2m1,attributes(d2m1$var)$names[3]))

plot(ncvar_get(d2m1,attributes(d2m1$var)$names[3])-276~as.POSIXct(ncvar_get(d2m1,attributes(d2m1$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Temperature at 2 m (°C)",ylim=c(-35,15),xlab='',cex=0.3)

points(ncvar_get(d2tm,attributes(d2tm$var)$names[3])-276~as.POSIXct(ncvar_get(d2tm,attributes(d2tm$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Temperature at 2 m (°C)",ylim=c(-35,15),xlab='',cex=0.3,col=2)

points(ncvar_get(d2m,attributes(d2m$var)$names[3])-276~as.POSIXct(ncvar_get(d2m,attributes(d2m$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Temperature at 2 m (°C)",ylim=c(-35,15),xlab='',cex=0.3,col=4)

points(ncvar_get(d2m16,attributes(d2m16$var)$names[3])-276~as.POSIXct(ncvar_get(d2m16,attributes(d2m16$dim)$names[1]),format='%m/%d, %H:%M',tz='UTC'),type='o',ylab="Temperature at 2 m (°C)",ylim=c(-35,15),xlab='',cex=0.3,col=5)




