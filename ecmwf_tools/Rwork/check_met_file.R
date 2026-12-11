rm(list=ls())
library('ncdf4')
library('rhdf5')

setwd("/home/hlim/ed2-legacy/ed_driver/Hyungwoo_Spruce")

mon1<-c('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')
mon2<-c(paste('0',1:9,sep=''),10:12)
yr<-2011:2015

for (j in 1:5){
pdf(file=noquote(paste('year_',yr[j],'_month1.pdf',sep="")))
par(mfrow=c(6,4))
par(mai=c(0.3,0.3,0.3,0.3))
for (i in 1:6){
AA<-H5Fopen(paste('BORSOU_MET_',yr[j],mon1[i],'.h5',sep=''))
sp<-nc_open(paste('ecmwf/sp_',yr[j],'-',mon2[i],'.nc',sep=''))
tp<-nc_open(paste('ecmwf/tp_',yr[j],'-',mon2[i],'.nc',sep=''))
u10<-nc_open(paste('ecmwf/u10_',yr[j],'-',mon2[i],'.nc',sep=''))
t2m<-nc_open(paste('ecmwf/t2m_',yr[j],'-',mon2[i],'.nc',sep=''))

plot(ncvar_get(sp,attributes(sp$var)$names[3])~AA$pres,main=paste(yr[j],mon1[i]))
plot(ncvar_get(tp,attributes(tp$var)$names[3])~AA$prate)
plot(ncvar_get(t2m,attributes(t2m$var)$names[3])~AA$tmp)
plot(abs(ncvar_get(u10,attributes(u10$var)$names[3]))~AA$ugrd)
}

pdf(file=(paste('year_',yr[j],'_month2.pdf',sep='')))
par(mfrow=c(6,4))
par(mai=c(0.3,0.3,0.3,0.3))
for (i in 7:12){
AA1<-H5Fopen(paste('BORSOU_MET_',yr[j],mon1[i],'.h5',sep=''))
sp1<-nc_open(paste('ecmwf/sp_',yr[j],'-',mon2[i],'.nc',sep=''))
tp1<-nc_open(paste('ecmwf/tp_',yr[j],'-',mon2[i],'.nc',sep=''))
u101<-nc_open(paste('ecmwf/u10_',yr[j],'-',mon2[i],'.nc',sep=''))
t2m1<-nc_open(paste('ecmwf/t2m_',yr[j],'-',mon2[i],'.nc',sep=''))
plot(ncvar_get(sp1,attributes(sp1$var)$names[3])~AA1$pres,main=paste(yr[j],mon1[i]))
plot(ncvar_get(tp1,attributes(tp1$var)$names[3])~AA1$prate)
plot(ncvar_get(t2m1,attributes(t2m1$var)$names[3])~AA1$tmp)
plot(abs(ncvar_get(u101,attributes(u101$var)$names[3]))~AA1$ugrd)
}
}


pdf(file='H5_file_datacheck.pdf')
par(mfrow=c(5,4))
par(mai=c(.3,0.3,0.3,0.3))
for (j in 1:5){
pres<-NULL
prate<-NULL
tmp<-NULL
ugrd<-NULL

for (i in 1:12){
A2<-H5Fopen(paste('BORSOU_MET_',yr[j],mon1[i],'.h5',sep=''))
pres<-c(pres,A2$pres)
prate<-c(prate,A2$prate)
tmp<-c(tmp,A2$tmp)
ugrd<-c(ugrd,A2$ugrd)
}
plot(pres,ylab='pres',cex=0,type='o')
mtext(paste(yr[j]),cex=0.75,adj=0)
mtext('pres',cex=0.75,adj=1)
plot(prate,ylab='prate',cex=0,type='o')
mtext('prate',cex=0.75,adj=1)
plot(tmp,ylab='tmp',cex=0,type='o')
mtext('tmp',cex=0.75,adj=1)
plot(ugrd,ylab='ugrd',cex=0,type='o')
mtext('ugrd',cex=0.75,adj=1)
}

