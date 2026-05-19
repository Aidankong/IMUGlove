#include "system.h"


/////////////////////////////////////////////////////////////////////////////////////
//数据拆分宏定义，在发送大于1字节的数据类型时，比如int16、float等，需要把数据拆分成单独字节进行发送
#define BYTE0(dwTemp)       ( *( (char *)(&dwTemp)		) )
#define BYTE1(dwTemp)       ( *( (char *)(&dwTemp) + 1) )
#define BYTE2(dwTemp)       ( *( (char *)(&dwTemp) + 2) )
#define BYTE3(dwTemp)       ( *( (char *)(&dwTemp) + 3) )
	

u8 SendBuf[256];
///*/*全局变量*///目前用不上
//short gyrox,gyroy,gyroz;	//陀螺仪原始数据
//float temp;					//温度
//float ax,ay,az,gx,gy,gz = 0;
//*/

void All_Init()
{
    Stm32_Clock_Init(9);//时钟设置 //【1】
	  SysTick_Config(72000);        
    NVIC_SetPriority(SysTick_IRQn,NVIC_EncodePriority(NVIC_GetPriorityGrouping(), 3,3)); //【4】
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);                                      //【3】      
    
  
    //EXTIX_Init();
   
	
	       
	uart_init( 72 , 115200 );		        //串口初始化为115200
	JTAG_Set(SWD_ENABLE);                   //使能JTAG
	Adc_Init();	
	LED_Init();		  		  	            //初始化LED    //LED_Debug_Init(); //普中开发板上用的    
    LED1=0;	
    LED0=0;
	LED2=0;
		
   
	//RTC_Init();
//  MPU_Init(1);
//	MPU_Init(2);            
//	MPU_Init(3);
//	MPU_Init(4);
//	MPU_Init(5);
//	MPU_Init(6);
	
////////////////////////    mpu_dmp_init(1);
////////////////////////    mpu_dmp_init(2);
////////////////////////	mpu_dmp_init(3);
////////////////////////	mpu_dmp_init(4);
////////////////////////	mpu_dmp_init(5);
////////////////////////	mpu_dmp_init(6);
////////////////////////	
////////////////////////    delay_ms(500);	
////////////////////////	delay_ms(500);	
////////////////////////  	delay_ms(500);	//延时1.5S

  
}
void SendData()
{
	float temp_f=0;
	u8 cnt=0;	
	SendBuf[cnt++]=0xAB;//帧头

	temp_f=Six_Mpus_0x68.pitch_1;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	
	temp_f=Six_Mpus_0x68.roll_1;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.yaw_1;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x68.pitch_2;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.roll_2;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.yaw_2;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x68.pitch_3;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.roll_3;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.yaw_3;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);	
	
	temp_f=Six_Mpus_0x68.pitch_4;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.roll_4;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.yaw_4;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x68.pitch_5;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.roll_5;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.yaw_5;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x68.pitch_6;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.roll_6;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x68.yaw_6;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x69.pitch_1;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.roll_1;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.yaw_1;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x69.pitch_2;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.roll_2;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.yaw_2;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x69.pitch_3;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.roll_3;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.yaw_3;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x69.pitch_4;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.roll_4;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.yaw_4;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x69.pitch_5;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.roll_5;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.yaw_5;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	temp_f=Six_Mpus_0x69.pitch_6;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.roll_6;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	temp_f=Six_Mpus_0x69.yaw_6;
	SendBuf[cnt++] = BYTE0(temp_f);
	SendBuf[cnt++] = BYTE1(temp_f);
	SendBuf[cnt++] = BYTE2(temp_f);
	SendBuf[cnt++] = BYTE3(temp_f);
	
	SendBuf[cnt++]=0xCE;
	USART1_SendArray(SendBuf,cnt);
}
int main(void) {
    
    int cnt=0;
    All_Init();
	
	//蓝牙
//    RCC->APB2ENR|=1<<2;     //使能PORTA时钟

//  	GPIOA->CRH&=0XFFFFF00F;	//PB12设置成输入，默认下拉	  4
//  	GPIOA->CRH|=0X00000440; 
//	  				   
	 // GPIOA->BSRR|=1<<12;	   
	 while(1) {


        Duty_Loop();
        if(   (Six_Mpus_0x69.read1+Six_Mpus_0x69.read2+Six_Mpus_0x69.read3
              +Six_Mpus_0x69.read4+Six_Mpus_0x69.read5+Six_Mpus_0x69.read6
	          +Six_Mpus_0x68.read1+Six_Mpus_0x68.read2+Six_Mpus_0x68.read3
              +Six_Mpus_0x68.read4+Six_Mpus_0x68.read5+Six_Mpus_0x68.read6 )    >=12 ){
	    	
            all_2_zero();
			//cnt++;
			//if(cnt>10)
			//{
			SendData();
				//cnt=0;
			//}
            //printf("一次循环  success_%d  fail_%d\r\n",sucess_cnt,fail_cnt); 
		    sucess_cnt=0; 
		    fail_cnt=0;
			//printf("AB%.1f BBBBBBBBBBBBBBBBBBBBBC",sucess_cnt,fail_cnt);	  
	    }
	
	
	
        st.hw->addr=0x69;  //切换地址
        Six_Mpus_Work(MPU_ADDR_0X69 , &SELECT_ONE_MPU_By0x69 , &LOCK_ONE_MPU_By0x69, &Six_Mpus_0x69);    
	
        st.hw->addr=0x68;  //切换地址
        Six_Mpus_Work(MPU_ADDR_0X68 , &SELECT_ONE_MPU_By0x68 , &LOCK_ONE_MPU_By0x68, &Six_Mpus_0x68);
  
		

	  
    }
}
