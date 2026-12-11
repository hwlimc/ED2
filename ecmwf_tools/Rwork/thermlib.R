calc.sh = function(dewptk, prss){
## Constants
  cll = c(.6105851e3, .4440316e2, .1430341e1, .2641412e-1,
        .2995057e-3, .2031998e-5, .6936113e-8, .2564861e-11, 
        -.3704404e-13)
  ep = 0.01801505/0.02897
## conversion
  dewpt = dewptk-273.15  # convert to celsius
## mixing ratio
  eslf = cll[1] + dewpt * (cll[2] + dewpt * (cll[3] + dewpt * (
         cll[4] + dewpt * (cll[5] + dewpt * (cll[6] + dewpt * (
         cll[7] + dewpt * (cll[8] + dewpt * cll[9])))))))
## humidity
  sh = ep * eslf / (prss-eslf)
  return(sh)
}

calc.spechum = function(relhum,tempk,prss){
  ## kg water per kg air, with air mass including water
  ## relhum ranges from 0 to 1
  ## tempk in K
  ## prss in Pa
  l01.10 = c(54.842763,-6763.220,-4.210,0.000367)
  l02.10 = c(53.878,-1331.22,-9.44523,0.014025)
  ttt.10 = c(0.0415,218.80)

  l1fun = l01.10[1]+l01.10[2]/tempk+l01.10[3]*log(tempk)+l01.10[4]*tempk
  l2fun = l02.10[1]+l02.10[2]/tempk+l02.10[3]*log(tempk)+l02.10[4]*tempk
  ttfun = tanh(ttt.10[1]*(tempk-ttt.10[2]))
  eslf = exp(l1fun+ttfun*l2fun)
  pvap = relhum * eslf
  ep = 0.01801505/0.02897
  spechum=ep*pvap/(prss-(1.0-ep)*pvap) 
  #mixrat=ep*pvap/(prss-pvap) # mixing ratio is with respect to dry air
  return(spechum)
}

