#include "loop.h"

loop_t loop;


void Loop_err_clear(void)
{
	loop.err_flag = 0;
}



void Loop_check()
{
    //printf("ffffff\r\n");
    loop.time++; //u16
	loop.cnt_2ms++;
	loop.cnt_5ms++;
	loop.cnt_10ms++;
	loop.cnt_20ms++;
	loop.cnt_50ms++;
	loop.cnt_100ms++;
	loop.cnt_120ms++;
	loop.cnt_500ms++;
	if( loop.check_flag == 1)
	{
		loop.err_flag ++;     	// 每累加一次 说明代码没有在周期内跑完
	}
	else
	{	
		loop.check_flag = 1;	// 启动检查     //将check——flag由0变1，启动Duty_Loop()的主要功能
	}

}


void Duty_Loop()   					// Time Base: 1ms
{
    
	if( loop.check_flag == 1 )
	{
		
		Duty_1ms();							//??1ms???
		
		if( loop.cnt_2ms >= 2 )
		{
			loop.cnt_2ms = 0;
			Duty_2ms();						//??2ms???
		}
		if( loop.cnt_5ms >= 5 )
		{
			loop.cnt_5ms = 0;
			Duty_5ms();						//??5ms???
		}
		if( loop.cnt_10ms >= 10 )
		{
			loop.cnt_10ms = 0;
			Duty_10ms();					//??10ms???
		}
		if( loop.cnt_20ms >= 20 )
		{
			loop.cnt_20ms = 0;
			Duty_20ms();					//??20ms???
		}
		if( loop.cnt_50ms >= 50 )
		{
			loop.cnt_50ms = 0;
			Duty_50ms();					//??50ms???
		}
		if( loop.cnt_100ms >= 100 )
		{
			loop.cnt_100ms = 0;
			Duty_100ms();					//??50ms???
			
		}		
		if( loop.cnt_120ms >=120)
		{
			loop.cnt_120ms = 0;
			Duty_120ms();
		 
		}
		if( loop.cnt_500ms >=500)
		{
			loop.cnt_500ms = 0;
			Duty_500ms();		 
		}
		loop.check_flag = 0;				// 没有超时完成
	}
}


void Duty_1ms()
{
}

void Duty_2ms()
{
}






//static u8 SELECT_ONE_MPU_By0x68= 1 ;   //该变量对其他源文件隐藏
//static u8 SELECT_ONE_MPU_By0x69= 4 ;   //因为同一个数字用同一个总线，所以最好错开；但好像不错开也没事
//static u8 LOCK_ONE_MPU_By0x68  = 0 ;
//static u8 LOCK_ONE_MPU_By0x69  = 0 ;

SIX_MPUS_STAT_S Six_Mpus_0x68 , Six_Mpus_0x69;


u8 SELECT_ONE_MPU_By0x68= 1 ;   //该变量对其他源文件不隐藏
u8 SELECT_ONE_MPU_By0x69= 4 ;   //因为同一个数字用同一个总线，所以最好错开；但好像不错开也没事
u8 LOCK_ONE_MPU_By0x68  = 0 ;
u8 LOCK_ONE_MPU_By0x69  = 0 ;
u32 fail_cnt=0;
u32 sucess_cnt=0;


//函数功能：相同地址(0x68/0x69)的六个mpu6050执行工作
//输入：只能输入1或0，
//函数返回值：0，正确;1，输入错误，不是1或0。
u8 Six_Mpus_Work( u8 mpu_addr_set , u8* select_one_mpu , u8* lock_one_mpu ,SIX_MPUS_STAT_S* six_mpus_ptr){
	IS_RIGHT_PARAM( IS_NUMBER_VOLT(mpu_addr_set) ); //判断输入参数是否1或0，该行可删除
	MPU_ADDR_SET=mpu_addr_set;//改变地址的宏
    switch(*select_one_mpu){
	    
	    case 1:
		    if(  (six_mpus_ptr->MPU1_Init_Success_Flag) ==0  ){
	            if(mpu_dmp_init( (*select_one_mpu) )==0){
		            (six_mpus_ptr->MPU1_Init_Success_Flag) = 1;//初始化成功
		            printf("MPU%d init successfully\r\n", ( (*select_one_mpu)+mpu_addr_set*6 )  );  //初始化成功后要等SELECT_ONE_MPU的
	                                                                    //下一个轮回才能再次激活此mpu_dmp_get_data
				}else{
		            printf("MPU%d init failed\r\n",( (*select_one_mpu)+mpu_addr_set*6 ));//初始化不成功就去操作下一个mpu了，SELECT_ONE_MPU
					                                                    //下一个轮回才能再次初始化操作;
					                                                    //如果下次初始化成功了，那么读到数据就是下下次了	            
																	 
			    }
            }else{
                (*lock_one_mpu)=1;//此处上锁，因为MPU1_Init_Success_Flag已经=1，代码走到这里，正是需要不断激活mpu_dmp_get_data的时候  				
	            if(mpu_dmp_get_data( &(six_mpus_ptr->pitch_1) , &(six_mpus_ptr->roll_1) , &(six_mpus_ptr->yaw_1) ,(*select_one_mpu) )==0){			            
				    (*lock_one_mpu)=0; //解锁
					  //        printf("MPU%d  %.1f   %.1f   %.1f   \r\n",(*select_one_mpu),(six_mpus_ptr->pitch_1),(six_mpus_ptr->roll_1),(six_mpus_ptr->yaw_1) );	
					six_mpus_ptr->read1=1; 
					sucess_cnt++;
			    }else{
				    six_mpus_ptr->Mpu1_Dmp_Get_Data_Attampt_Cnt++;
					fail_cnt++;
				    if(six_mpus_ptr->Mpu1_Dmp_Get_Data_Attampt_Cnt>=200){   //(200)*5=1000ms=1s
					    six_mpus_ptr->Mpu1_Dmp_Get_Data_Attampt_Cnt=0;
					    (*lock_one_mpu)=0;    
				    }
						
                }   
            }
			break;
		
		case 2:
			if( (six_mpus_ptr->MPU2_Init_Success_Flag) ==0){
	            if(mpu_dmp_init((*select_one_mpu))==0){
		            (six_mpus_ptr->MPU2_Init_Success_Flag) = 1;//初始化成功
		            printf("MPU%d init successfully\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
	            }else{
		            printf("MPU%d init falied\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
	            }
            }else{	    
	            (*lock_one_mpu)=1;
				if(mpu_dmp_get_data( &(six_mpus_ptr->pitch_2) , &(six_mpus_ptr->roll_2) , &(six_mpus_ptr->yaw_2) ,(*select_one_mpu) )==0){	
		            (*lock_one_mpu)=0;
					//printf("MPU%d  %.1f   %.1f   %.1f   \r\n",(*select_one_mpu),(six_mpus_ptr->pitch_2) , (six_mpus_ptr->roll_2) , (six_mpus_ptr->yaw_2) );	
                    six_mpus_ptr->read2=1;
					sucess_cnt++;      
				}else{
				    six_mpus_ptr->Mpu2_Dmp_Get_Data_Attampt_Cnt++;
					fail_cnt++;
				    if(six_mpus_ptr->Mpu2_Dmp_Get_Data_Attampt_Cnt>=200){   //(200)*5=1000ms=1s
					    six_mpus_ptr->Mpu2_Dmp_Get_Data_Attampt_Cnt=0;
						(*lock_one_mpu)=0;    
					}
						
				}
	        }
			break;
		
		case 3:
			if( (six_mpus_ptr->MPU3_Init_Success_Flag) ==0 ){
	            if(mpu_dmp_init((*select_one_mpu))==0){
		            (six_mpus_ptr->MPU3_Init_Success_Flag) = 1;//初始化成功
		            printf("MPU%d初始化成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) ); 
	            }else{
		            printf("MPU%d初始化未成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
	            }
            }else{	    
	            (*lock_one_mpu)=1;
				if(mpu_dmp_get_data( &(six_mpus_ptr->pitch_3) , &(six_mpus_ptr->roll_3) , &(six_mpus_ptr->yaw_3) ,(*select_one_mpu) )==0){	
		            (*lock_one_mpu)=0;
				//	printf("MPU%d  %.1f   %.1f   %.1f   \r\n" , (*select_one_mpu) , (six_mpus_ptr->pitch_3) , (six_mpus_ptr->roll_3) , (six_mpus_ptr->yaw_3));	
		            
					six_mpus_ptr->read3=1;
					sucess_cnt++;
				}else{
				    six_mpus_ptr->Mpu2_Dmp_Get_Data_Attampt_Cnt++;fail_cnt++;
				    if(six_mpus_ptr->Mpu2_Dmp_Get_Data_Attampt_Cnt>=200){   //(200)*5=1000ms=1s
					    six_mpus_ptr->Mpu2_Dmp_Get_Data_Attampt_Cnt=0;
						(*lock_one_mpu)=0;    
					}
						
				}
	        }
			break;
		
		case 4:
			if( (six_mpus_ptr->MPU4_Init_Success_Flag) ==0){
	            if(mpu_dmp_init((*select_one_mpu))==0){
		            (six_mpus_ptr->MPU4_Init_Success_Flag) = 1;//初始化成功
		            printf("MPU%d初始化成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
	            }else{
		            printf("MPU%d初始化未成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
	            }
            }else{
                (*lock_one_mpu)=1;				
	            if(mpu_dmp_get_data( &(six_mpus_ptr->pitch_4) , &(six_mpus_ptr->roll_4) , &(six_mpus_ptr->yaw_4) ,(*select_one_mpu) )==0){	
		            (*lock_one_mpu)=0;
								six_mpus_ptr->read4=1;sucess_cnt++;
				//	printf("MPU%d  %.1f   %.1f   %.1f   \r\n" , (*select_one_mpu) , (six_mpus_ptr->pitch_4) , (six_mpus_ptr->roll_4) , (six_mpus_ptr->yaw_4) );	
		        }else{
				    six_mpus_ptr->Mpu4_Dmp_Get_Data_Attampt_Cnt++;
					fail_cnt++;
				    if(six_mpus_ptr->Mpu4_Dmp_Get_Data_Attampt_Cnt>=200){   //(200)*5=1000ms=1s
					    six_mpus_ptr->Mpu4_Dmp_Get_Data_Attampt_Cnt=0;
						(*lock_one_mpu)=0;    
					}
						
				}
	        }
			break;
		
		case 5:
			if( (six_mpus_ptr->MPU5_Init_Success_Flag) ==0){
	            if(mpu_dmp_init((*select_one_mpu))==0){
		            (six_mpus_ptr->MPU5_Init_Success_Flag) = 1;//初始化成功
		            printf("MPU%d初始化成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
	            }else{
		            printf("MPU%d初始化未成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ) );
				}
            }else{
                (*lock_one_mpu)=1;				
	            if(mpu_dmp_get_data( &(six_mpus_ptr->pitch_5), &(six_mpus_ptr->roll_5), &(six_mpus_ptr->yaw_5), (*select_one_mpu) )==0){	
		            (*lock_one_mpu)=0;
					six_mpus_ptr->read5=1;
					sucess_cnt++;
				//	       printf("MPU%d  %.1f   %.1f   %.1f   \r\n",(*select_one_mpu),(six_mpus_ptr->pitch_5), (six_mpus_ptr->roll_5), (six_mpus_ptr->yaw_5) ) ;	
		        }else{
                    fail_cnt++;
                    six_mpus_ptr->Mpu5_Dmp_Get_Data_Attampt_Cnt++;
				    if(six_mpus_ptr->Mpu5_Dmp_Get_Data_Attampt_Cnt>=200){   //(200)*5=1000ms=1s
                        six_mpus_ptr->Mpu5_Dmp_Get_Data_Attampt_Cnt=0;
                        (*lock_one_mpu)=0;    
					}		
				}
	        }
			break;
			
		case 6:
			if((six_mpus_ptr->MPU6_Init_Success_Flag)==0){
	            if(mpu_dmp_init((*select_one_mpu))==0){
		            (six_mpus_ptr->MPU6_Init_Success_Flag) = 1;//初始化成功
		            printf("MPU%d初始化成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ));
	            }else{
		            printf("MPU%d初始化未成功。\r\n",( (*select_one_mpu)+mpu_addr_set*6 ));
	            }
            }else{
                (*lock_one_mpu)=1;				
	            if(mpu_dmp_get_data( &(six_mpus_ptr->pitch_6)   , &(six_mpus_ptr->roll_6)   , &(six_mpus_ptr->yaw_6) , (*select_one_mpu) )==0){	
		            (*lock_one_mpu)=0;
					six_mpus_ptr->read6=1;
					sucess_cnt++;
		//			      printf("MPU%d  %.1f   %.1f   %.1f   \r\n" , (*select_one_mpu) , (six_mpus_ptr->pitch_6) , (six_mpus_ptr->roll_6) , (six_mpus_ptr->yaw_6) ) ;	
		        }else{
				    six_mpus_ptr->Mpu6_Dmp_Get_Data_Attampt_Cnt++;
					fail_cnt++;
				    if( six_mpus_ptr->Mpu6_Dmp_Get_Data_Attampt_Cnt >= 200 ){   //(200)*5=1000ms=1s
					    six_mpus_ptr->Mpu6_Dmp_Get_Data_Attampt_Cnt=0;
						  
						(*lock_one_mpu)=0;    
					}
						
				}
	        }
		    break;
		
	}
    if((*lock_one_mpu)){
		//do nothing
	}else{
	    (*select_one_mpu)++;
	    if((*select_one_mpu)>=7)  (*select_one_mpu)=1;
	}	
    return 0;	
}


void all_2_zero(void){
    Six_Mpus_0x69.read1=0;
	Six_Mpus_0x69.read2=0;
	Six_Mpus_0x69.read3=0;
	Six_Mpus_0x69.read4=0;
	Six_Mpus_0x69.read5=0;
	Six_Mpus_0x69.read6=0;
	
	Six_Mpus_0x68.read1=0;
	Six_Mpus_0x68.read2=0;
	Six_Mpus_0x68.read3=0;
	Six_Mpus_0x68.read4=0;
	Six_Mpus_0x68.read5=0;
	Six_Mpus_0x68.read6=0;

}
void Duty_5ms()
{

}		
		
		

void Duty_10ms()
{	  
}

void Duty_20ms()
{
    

}

void Duty_50ms()
{
    
}

void Duty_100ms()
{
    
}

void Duty_120ms()
{

}


u8 Count=0;
void Duty_500ms()
{
   u16 adcx;
   Count++;
   if(Count==4){
      LED0=!LED0; 		
   }else if(Count==8){
      LED1=!LED1;
   }else if(Count==16){
	   LED2=!LED2;   
   } else if(Count>16){
	  Count=0;
	  adcx=Get_Adc_Average(ADC_CH1,10);
	  adcx=(float)adcx*(3.3/4096);
   } else{
   
   }

}
