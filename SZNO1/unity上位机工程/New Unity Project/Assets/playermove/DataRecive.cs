using UnityEngine;
using System.Collections;
using System.IO.Ports;
using System;
using System.Collections.Generic;
using System.Threading;
using System.Text;
public class DataRecive : MonoBehaviour {
	private SerialPort sp;
	private Thread recvThread;
	public FingerMove finger_root;
	public FingerMove finger_top;
	public FingerMove finger_root1;
	public FingerMove finger_top1;
	public FingerMove finger_root2;
	public FingerMove finger_top2;
	public FingerMove finger_root3;
	public FingerMove finger_top3;
	public FingerMove finger_root4;
	public FingerMove finger_top4;
	public FingerMove finger_root5;
	public FingerMove finger_top5;
	public angelTest cube;
	public int initFlag=0;

	byte temp=0;
	int cnt=0;
	byte[] buff = new byte[256];
	float[] finger_root_pit = new float[6];
	float[] finger_top_pit = new float[6];
	float[] finger_root_roll = new float[6];
	float[] finger_top_roll = new float[6];
	float[] finger_root_yaw = new float[6];
	float[] finger_top_yaw = new float[6];

	float[] finger_root_pit_old = new float[6];
	float[] finger_top_pit_old = new float[6];
	float[] finger_root_roll_old = new float[6];
	float[] finger_top_roll_old = new float[6];
	float[] finger_root_yaw_old = new float[6];
	float[] finger_top_yaw_old = new float[6];

	float[] delta_root_pit	=new float[6];
	float[] delta_root_roll	=new float[6];
	float[] delta_root_yaw	=new float[6];
	float[] delta_top_pit	=new float[6];
	float[] delta_top_roll	=new float[6];
	float[] delta_top_yaw	=new float[6];

	public float[] offset_root_yaw	=new float[6];
	public float[] offset_top_yaw	=new float[6];
	// Use this for initialization
	void Start () {
		sp = new SerialPort("COM3",115200,Parity.None,8,StopBits.One);
		if(!sp.IsOpen)
		{
			sp.Open();
		}
		print("uart init succeed!");
		recvThread = new Thread(ReciveData);
		recvThread.Start();
	}
	private void ReciveData()
	{
		try
		{
			while(true)
			{
				temp=(byte)sp.ReadByte();
				if(temp==0xAB&&cnt==0)//开始接收
				{
					cnt++;
				}
				else if(cnt>=1&&cnt<=144)
				{
					buff[cnt-1]=temp;
					cnt++;					//print(cnt);
				}
				else if(cnt==145&&temp==0xCE)//接收成功，结束接收
				{
					cnt=0;
					for(int i=0;i<6;i++)
					{
						finger_root_pit_old[i] 	= finger_root_pit[i];
						finger_top_pit_old[i] 	= finger_top_pit[i];
						finger_root_roll_old[i] = finger_root_roll[i];
						finger_top_roll_old[i] 	= finger_top_roll[i];
						finger_root_yaw_old[i] 	= finger_root_yaw[i];
						finger_top_yaw_old[i] 	= finger_top_yaw[i];
						
						
						finger_root_pit[i]=BitConverter.ToSingle(buff,i*12);//(float)((buff[i*12]<<24)|(buff[i*12+1]<<16)|(buff[i*12+2]<<8)|buff[i*12+3]);
						finger_root_roll[i]=BitConverter.ToSingle(buff,i*12+4);//(float)((buff[i*12+4]<<24)|(buff[i*12+5]<<16)|(buff[i*12+6]<<8)|buff[i*12+7]);
						finger_root_yaw[i]=BitConverter.ToSingle(buff,i*12+8);//(float)((buff[i*12+8]<<24)|(buff[i*12+9]<<16)|(buff[i*12+10]<<8)|buff[i*12+11]);
						finger_top_pit[i]=BitConverter.ToSingle(buff,i*12+72);//(float)((buff[i*12+72]<<24)|(buff[i*12+72+1]<<16)|(buff[i*12+72+2]<<8)|buff[i*12+72+3]);
						finger_top_roll[i]=BitConverter.ToSingle(buff,i*12+72+4);//(float)((buff[i*12+72+4]<<24)|(buff[i*12+72+5]<<16)|(buff[i*12+72+6]<<8)|buff[i*12+72+7]);
						finger_top_yaw[i]=BitConverter.ToSingle(buff,i*12+72+8);//(float)((buff[i*12+72+8]<<24)|(buff[i*12+72+9]<<16)|(buff[i*12+72+10]<<8)|buff[i*12+72+11]);
						//print(finger_root_pit[0]);
						if(initFlag==0)
						{
							offset_top_yaw[i]=finger_top_yaw[i];
							offset_root_yaw[i]=finger_root_yaw[i];

						}
						delta_root_pit[i]	=finger_root_pit[i]-   finger_root_pit_old[i]; 	
						delta_root_roll[i]	=finger_root_roll[i]-  finger_top_pit_old[i] ;	
						delta_root_yaw[i]	=finger_root_yaw[i]-   finger_root_roll_old[i] ;
						delta_top_pit[i]	=finger_top_pit[i]-    finger_top_roll_old[i] 	;
						delta_top_roll[i]	=finger_top_roll[i]-   finger_root_yaw_old[i] 	;
						delta_top_yaw[i]	=finger_top_yaw[i]-    finger_top_yaw_old[i] 	;



					}
					initFlag=1;
					finger_root.RotaeSpeed=finger_root_pit[0];//+finger_root_roll[5];
					finger_top.RotaeSpeed=-finger_top_pit[0];//-(finger_top_pit[0]+finger_root_pit[0]-finger_root_roll[5]/2);
					finger_root1.RotaeSpeed=finger_root_pit[1];//+finger_root_roll[5];
					finger_top1.RotaeSpeed=-(finger_top_pit[1]);//+finger_root_pit[1]-finger_root_roll[5]/2);
					finger_root2.RotaeSpeed=finger_root_pit[2];//+finger_root_roll[5];
					finger_top2.RotaeSpeed=-(finger_top_pit[2]);//+finger_root_pit[2]-finger_root_roll[5]/2);
					finger_root3.RotaeSpeed=finger_root_pit[3];//+finger_root_roll[5];
					finger_top3.RotaeSpeed=-(finger_top_pit[3]);//+finger_root_pit[3]-finger_root_roll[5]/2);
					finger_root4.RotaeSpeed=finger_root_pit[4];//+finger_root_roll[5];
					finger_top4.RotaeSpeed=-(finger_top_pit[4]);//+finger_root_pit[4]-finger_root_roll[5]/2);
					finger_root5.RotaeSpeed=finger_top_pit[5];
					finger_top5.RotaeSpeed=-(finger_root_roll[5]);

					//finger_top5.RotaeSpeed_roll=finger_root_roll[5];
					//finger_top5.RotaeSpeed_roll=-(finger_top_pit[5]-finger_root_roll[5]);
					//finger_top5.RotaeSpeed=-(finger_root_roll[5]);


					finger_root5.RotaeSpeed_yaw=-(finger_top_yaw[5]-offset_top_yaw[5]);//(-finger_top_yaw[5]+finger_top_yaw_old[5])/5;
					finger_top5.RotaeSpeed_yaw=-(finger_root_yaw[5]-offset_root_yaw[5])-finger_root5.RotaeSpeed_yaw;//(-finger_root_yaw[5]+finger_root_yaw_old[5])/5-finger_root5.RotaeSpeed_yaw;

					//finger_root.RotaeSpeed_yaw=-(finger_root_yaw[0]-offset_root_yaw[0])-finger_top5.RotaeSpeed_yaw;
					//finger_root1.RotaeSpeed_yaw=-(finger_root_yaw[1]-offset_root_yaw[1])-finger_top5.RotaeSpeed_yaw;
					//finger_root2.RotaeSpeed_yaw=-(finger_root_yaw[2]-offset_root_yaw[2])-finger_top5.RotaeSpeed_yaw;
					//finger_root3.RotaeSpeed_yaw=-(finger_root_yaw[3]-offset_root_yaw[3])-finger_top5.RotaeSpeed_yaw;
					//finger_root4.RotaeSpeed_yaw=-(finger_root_yaw[4]-offset_root_yaw[4])-finger_top5.RotaeSpeed_yaw;
					
					//cube.angel=finger_root_pit[0];
					//finger_root_pit[0]=BitConverter.ToSingle(buff,0);
					//print(finger_root_pit[0]);
					//print("Data Recive Success!");
				}
				else if(cnt==145&&temp!=0xCE)
				{
					cnt=0;
					print("Data Recive Failed!");
				}
				
			}

		}
		catch(Exception ex)
		{
			Debug.Log(ex);
			print("erro!!");
		}
	}
	void OnApplicationQuit()
	{
		sp.Close();
	}
	// Update is called once per frame
	void Update () {
		if (Input.GetKey(KeyCode.Q))
		{
			initFlag=0;
		}
	}
}
