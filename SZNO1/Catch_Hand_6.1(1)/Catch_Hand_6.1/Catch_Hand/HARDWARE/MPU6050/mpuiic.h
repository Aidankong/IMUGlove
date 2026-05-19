#ifndef __MPUIIC_H
#define __MPUIIC_H
#include "sys.h"
#define IS_RIGHT_PARAM(x) \
{	if(x) ((void)0);      \
    else {                \
		printf("error:wrong param!\r\n");\
	    return 1;         \
	}                     \
}                         \

#define IS_NUMBER_VOLT(volt) ( ((volt)==1) || ((volt)==0) )
#define IS_SDA_NUM(pin)  ( ((pin)==1)||\
                         ( (pin)==2)||\
                         ( (pin)==3)||\
                         ( (pin)==4)||\
                         ( (pin)==5)||\
                         ( (pin)==6) )

//单一IO方向设置
#define MPU_SDA6_OUT() {GPIOB->CRH&=0XF0FFFFFF; GPIOB->CRH|=3<<24;}//PB14
#define MPU_SDA6_IN()  {GPIOB->CRH&=0XF0FFFFFF; GPIOB->CRH|=8<<24;}//PB14

#define MPU_SDA5_OUT() {GPIOB->CRH&=0XFFFFF0FF; GPIOB->CRH|=3<<8;}//PB10 
#define MPU_SDA5_IN()  {GPIOB->CRH&=0XFFFFF0FF; GPIOB->CRH|=8<<8;}

#define MPU_SDA4_OUT() {GPIOB->CRL&=0XFFFFFFF0; GPIOB->CRL|=3<<0;}//PB0 
#define MPU_SDA4_IN()  {GPIOB->CRL&=0XFFFFFFF0; GPIOB->CRL|=8<<0;}//PB0										   

#define MPU_SDA3_OUT() {GPIOA->CRL&=0XF0FFFFFF; GPIOA->CRL|=3<<24;}//PA6 
#define MPU_SDA3_IN()  {GPIOA->CRL&=0XF0FFFFFF; GPIOA->CRL|=8<<24;}//PA6		

#define MPU_SDA2_OUT() {GPIOA->CRL&=0XFFF0FFFF; GPIOA->CRL|=3<<16;}//PA4 
#define MPU_SDA2_IN()  {GPIOA->CRL&=0XF0F0FFFF; GPIOA->CRL|=8<<16;}//PA4

#define MPU_SDA1_OUT() {GPIOA->CRL&=0XFFFFF0FF; GPIOA->CRL|=3<<8;}//PA2 
#define MPU_SDA1_IN()  {GPIOA->CRL&=0XF0FFF0FF; GPIOA->CRL|=8<<8;}//PA2


#define MPU_SCL6_OUT() {GPIOB->CRH&=0X0FFFFFFF; GPIOB->CRH|=3<<28;}//PB15 
#define MPU_SCL5_OUT() {GPIOB->CRH&=0XFFFF0FFF; GPIOB->CRH|=3<<12;}//PB11
#define MPU_SCL4_OUT() {GPIOB->CRL&=0XFFFFFF0F; GPIOB->CRL|=3<<4;} //PB1
#define MPU_SCL3_OUT() {GPIOA->CRL&=0X0FFFFFFF; GPIOA->CRL|=3<<28;}//PA7
#define MPU_SCL2_OUT() {GPIOA->CRL&=0XFF0FFFFF; GPIOA->CRL|=3<<20;}//PA5
#define MPU_SCL1_OUT() {GPIOA->CRL&=0XFFFF0FFF; GPIOA->CRL|=3<<12;}//PA3



//IO操作函数	 
#define MPU_IIC_SCL6    PBout(15) 		//SCL
#define MPU_IIC_SCL5    PBout(11) 		//SCL
#define MPU_IIC_SCL4    PBout(1) 		//SCL
#define MPU_IIC_SCL3    PAout(7) 		//SCL
#define MPU_IIC_SCL2    PAout(5) 		//SCL       //都是推挽输出 没必要输入
#define MPU_IIC_SCL1    PAout(3) 		//SCL

                                        //输出SDA
#define MPU_IIC_SDA6    PBout(14) 		//SDA   //PB14
#define MPU_IIC_SDA5    PBout(10) 		//SDA   //PB10
#define MPU_IIC_SDA4    PBout(0) 		//SDA   //PB0
#define MPU_IIC_SDA3    PAout(6) 		//SDA   //PA6
#define MPU_IIC_SDA2    PAout(4) 		//SDA   //PA4
#define MPU_IIC_SDA1    PAout(2) 		//SDA   //PA2

                                        //输入SDA 
#define MPU_READ_SDA6    PBin(14) 		//SDA   //PB14
#define MPU_READ_SDA5    PBin(10) 		//SDA   //PB10
#define MPU_READ_SDA4    PBin(0) 		//SDA   //PB0
#define MPU_READ_SDA3    PAin(6) 		//SDA   //PA6
#define MPU_READ_SDA2    PAin(4) 		//SDA   //PA4
#define MPU_READ_SDA1    PAin(2) 		//SDA   //PA2


//选择SDA、SCL引脚并进行特殊操作的函数
void MPU_SDA_OUT(u8 x);
void MPU_SDA_IN(u8 x);
void MPU_SCL_OUT(u8 x);
u8 SET_SDA_Vltg(u8 x,u8 voltage);
u8 SET_SCL_Vltg(u8 x,u8 voltage);
u8 READ_SDA_Vltg(u8 x);

//IIC过程函数
void MPU_IIC_Delay(void);				//MPU IIC延时函数
u8 MPU_IIC_Init(u8 x);                //初始化IIC的IO口				 
void MPU_IIC_Start(u8 x);				//发送IIC开始信号
void MPU_IIC_Stop(u8 x);	  			//发送IIC停止信号
void MPU_IIC_Send_Byte(u8 txd,u8 x);			//IIC发送一个字节
u8 MPU_IIC_Read_Byte(unsigned char ack,u8 x);//IIC读取一个字节
u8 MPU_IIC_Wait_Ack(u8 x); 				//IIC等待ACK信号
void MPU_IIC_Ack(u8 x);					//IIC发送ACK信号
void MPU_IIC_NAck(u8 x);				//IIC不发送ACK信号

//无源码
//void IMPU_IC_Write_One_Byte(u8 daddr,u8 addr,u8 data);
//u8 MPU_IIC_Read_One_Byte(u8 daddr,u8 addr);	  
#endif
















