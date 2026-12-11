library('ncdf4')
#setwd('/Users/hyli0001/git/ed2-legacy/ed2-forcing')
setwd("/home/hlim/ed2-legacy/ed_driver/Hyungwoo_Spruce/ecmwf/")

pdf(file="checking.pdf")
#x11()
par(mfrow=c(3,4))
mon2<-c(paste('0',c(1:9),sep=''),10:12)
for (i in 1:12){
d2m<-nc_open(paste('d2m_2012_',mon2[i],'.nc',sep=''))
d1m<-nc_open(paste('d2m_2012-',mon2[i],'.nc',sep=''))

print('d1m')
print(length(ncvar_get(d1m,attributes(d1m$dim)$names[1])))
print('d2m')
print(length(ncvar_get(d2m,attributes(d2m$dim)$names[1])))

ncvar_get(d2m,attributes(d2m$dim)$names[2])
ncvar_get(d2m,attributes(d2m$dim)$names[3])


plot(ncvar_get(d2m,attributes(d2m$var)$names[3])~ncvar_get(d1m,attributes(d1m$var)$names[3]))
abline(a=0,b=1)
}
