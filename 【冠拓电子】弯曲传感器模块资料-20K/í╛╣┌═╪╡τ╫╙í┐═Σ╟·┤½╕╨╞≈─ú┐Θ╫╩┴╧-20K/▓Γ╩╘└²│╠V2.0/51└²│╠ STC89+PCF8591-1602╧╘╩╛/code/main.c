/********************(C) COPRIGHT 2019 Crownto electronic **************************
 * 文件名  ：main.c
 * 描述    ：        
 * 硬件连接：
 * PCF8591:VCC -> 5V; GND -> GND; SCL -> P1.6;SDA -> P1.7; 
 * LCD1602:RS -> P2.5; RW -> P2.6; E -> P2.7;
 *         D0~D7 -> P0口
 * 弯曲传感器模块: VCC -> 5V; GND -> GND; AO -> AIN0; *
 * 功能描述：测量弯曲值液晶显示；
						 串口接收测量所得的弯曲值，电阻值（波特率9600）；
 *           可连接上位机显示浊度值；
 * 作者    ：冠拓电子
 * 淘宝    ：https://shop376667309.taobao.com
 * 网址    ：www.crownto.cn
**********************************************************************************/

#include <reg52.h>
#include <stdio.h>
#include "math.h"
#include "I2C.h"
#include "PCF8591.h"
#include "lcd.h"

typedef unsigned char uchar;
typedef unsigned char uint;

/**************外部变量定义************************/
int num=0; 
/**************变量定义***************************/
const float VCC =5.0; // 模块供电电压，ADC参考电压为V
const float R_DIV =20000.0; // 分压电阻为20KΩ
const float STRAIGHT_RESISTANCE =29949.0; // 平直时的电阻值  需修改
const float BEND_RESISTANCE =60000.0; // 90度弯曲时的电阻值  需修改
int flexADC;
float flexV=0.0;
float flexR=0.0;
float angle=0.0;


unsigned char V_disbuff[5]={0}; 
unsigned char R_disbuff[7]={0}; 
unsigned char A_disbuff[5]={0};




double ADC_Voltage=0.0;

long map(long x, long in_min, long in_max, long out_min, long out_max);


/*
 * 函数名：Get_Voltage_Value
 * 描述  ：获取PCF8591的转换电压值
 *         
 * 输入  ：无
 * 输出  ：无
 * 说明  ：
 *						AIN0(0X40):热敏电阻
 *						AIN1(0X41):悬空
 *					  AIN2(0X42):滑动变阻器
 *					  AIN3(0X43):光敏电阻
 */
void Get_Voltage_Value()
{
			ISendByte(PCF8591,0x40);
      num=IRcvByte(PCF8591);  //ADC0 模数转换1      PH电极
//		  TU =num * 5.0/ 255;  //转换为电压值
}

void BEND_Value_Conversion()
{
	  flexV=(num*5.0)/256;
	  flexR= R_DIV * (VCC / flexV-1.0);
	
		/*显示电压值*/
		V_disbuff[0]=(long int)(flexV*1000)/1000+'0';
		V_disbuff[1]=(long int)(flexV*1000)%1000/100+'0';	
		V_disbuff[2]=(long int)(flexV*1000)%100/10+'0';
		V_disbuff[3]=(long int)(flexV*1000)%10+'0';
	
		DisplaySingleChar(0x02,0,V_disbuff[0]);
		DisplaySingleChar(0x03,0,V_disbuff[1]);
		DisplaySingleChar(0x04,0,V_disbuff[2]);
		DisplaySingleChar(0x05,0,V_disbuff[3]);	
	
   /*显示电阻值*/
	  R_disbuff[0]=(long int)(flexR)/100000+'0';
	  R_disbuff[1]=(long int)(flexR)%100000/10000+'0';
	  R_disbuff[2]=(long int)(flexR)%10000/1000+'0';	
	  R_disbuff[3]=(long int)(flexR)%1000/100+'0';
	  R_disbuff[4]=(long int)(flexR)%100/10+'0';;
	  R_disbuff[5]=(long int)(flexR)%10+'0';
		
		DisplaySingleChar(0x02,1,R_disbuff[0]);
		DisplaySingleChar(0x03,1,R_disbuff[1]);
		DisplaySingleChar(0x04,1,R_disbuff[2]);
		DisplaySingleChar(0x05,1,R_disbuff[3]);
		DisplaySingleChar(0x06,1,R_disbuff[4]);
		DisplaySingleChar(0x07,1,R_disbuff[5]);


    /*显示角度值*/
		if(angle<0)
		{
		 	A_disbuff[0]='-';	
		  A_disbuff[1]=(int)(abs(angle))/100+'0';	
		  A_disbuff[2]=(int)(abs(angle))%100/10+'0';
		  A_disbuff[3]=(int)(abs(angle))%10+'0';
		}
		else
		{
			A_disbuff[0]=' ';	
		  A_disbuff[1]=(int)(angle)/100+'0';	
		  A_disbuff[2]=(int)(angle)%100/10+'0';
		  A_disbuff[3]=(int)(angle)%10+'0';
		}

		
		DisplaySingleChar(0x09,0,A_disbuff[0]);
		DisplaySingleChar(0x0a,0,A_disbuff[1]);
		DisplaySingleChar(0x0b,0,A_disbuff[2]);
		DisplaySingleChar(0x0c,0,A_disbuff[3]);	
	
}




/*
 * 函数名：main
 * 描述  ：主函数
 * 输入  ：无
 * 输出  ：无
 */
void main(void)
{

	LCDInit();	
  DisplayString(0x0,0,"  Welcome  TU  ");
	DisplayString(0x0,1,"Detection system");
	delay_1s();
	WriteCmd(LCD_CLS);
	
	DisplayString(0x0,0,"V:");
	DisplayString(0x7,0,"A:");
	DisplayString(0x0,1,"R:");	

	
	
	while(1)
	{	
		Get_Voltage_Value()	;	
    angle = map(flexR, STRAIGHT_RESISTANCE, BEND_RESISTANCE,0, 90.0);		
		BEND_Value_Conversion();
		delay_1s();

  }	
}

//map函数
long map(long x, long in_min, long in_max, long out_min, long out_max) {
 return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
}