#ifndef _LOOP_H
#define _LOOP_H

#include "sys.h"
#include "system.h"


//结构体类型定义
typedef struct
{
	u8   check_flag;  //周期任务检测标志 在循环开始前置1 结束时置0 判断其值可以检测循环是否正常执行
	u16  err_flag; //错误标记
	u16  cnt_1ms;
	u16  cnt_2ms;
	u16  cnt_5ms;
	u16  cnt_10ms;
	u16  cnt_20ms;
	u16  cnt_50ms;
	u16  cnt_100ms;
	u16  cnt_120ms;
	u16  cnt_500ms;
	u16  time;
}loop_t;



typedef struct
{
    u8 MPU1_Init_Success_Flag;
	u8 MPU2_Init_Success_Flag;
	u8 MPU3_Init_Success_Flag;
	u8 MPU4_Init_Success_Flag;
	u8 MPU5_Init_Success_Flag;
	u8 MPU6_Init_Success_Flag;
	float  pitch_1; float roll_1; float yaw_1;
	float  pitch_2; float roll_2; float yaw_2;
    float  pitch_3; float roll_3; float yaw_3;
    float  pitch_4; float roll_4; float yaw_4;
    float  pitch_5; float roll_5; float yaw_5;
    float  pitch_6; float roll_6; float yaw_6;
    u8 Mpu1_Dmp_Get_Data_Attampt_Cnt;
   	u8 Mpu2_Dmp_Get_Data_Attampt_Cnt;
    u8 Mpu3_Dmp_Get_Data_Attampt_Cnt;
    u8 Mpu4_Dmp_Get_Data_Attampt_Cnt;
    u8 Mpu5_Dmp_Get_Data_Attampt_Cnt;
    u8 Mpu6_Dmp_Get_Data_Attampt_Cnt;
    u8 read1;
    u8 read2;
    u8 read3;
    u8 read4;
    u8 read5;
    u8 read6;
    
	
}SIX_MPUS_STAT_S;


//duty函数
void Duty_1ms(void);
void Duty_2ms(void);
void Duty_5ms(void);
void Duty_10ms(void);
void Duty_20ms(void);
void Duty_50ms(void);
void Duty_100ms(void);
void Duty_120ms(void);
void Duty_500ms(void);

void Loop_err_clear(void);
void Duty_Loop(void);
void Loop_check(void);

//我的函数
u8 Six_Mpus_Work( u8 mpu_addr_set , u8* select_one_mpu , u8* lock_one_mpu ,SIX_MPUS_STAT_S* six_mpus_ptr);
void all_2_zero(void);


//变量可被其他文件连接                                                                                             
extern SIX_MPUS_STAT_S Six_Mpus_0x68 , Six_Mpus_0x69;
extern u8 SELECT_ONE_MPU_By0x68 ;   //该变量对其他源文件隐藏
extern u8 SELECT_ONE_MPU_By0x69 ;   //因为同一个数字用同一个总线，所以最好错开；但好像不错开也没事
extern u8 LOCK_ONE_MPU_By0x68   ;
extern u8 LOCK_ONE_MPU_By0x69   ;
extern u32 fail_cnt,sucess_cnt;
////////////
void all_2_zero(void);

#endif
