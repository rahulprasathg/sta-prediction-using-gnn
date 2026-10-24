module spi (clk,
    done,
    miso,
    mosi,
    rst,
    sck,
    ss,
    din,
    dout);
 input clk;
 output done;
 output miso;
 input mosi;
 input rst;
 input sck;
 input ss;
 input [7:0] din;
 output [7:0] dout;

 wire _024_;
 wire _025_;
 wire _026_;
 wire _027_;
 wire _028_;
 wire _029_;
 wire _030_;
 wire _031_;
 wire _032_;
 wire _033_;
 wire _034_;
 wire _035_;
 wire _036_;
 wire _037_;
 wire _038_;
 wire _039_;
 wire _040_;
 wire _041_;
 wire _042_;
 wire _043_;
 wire _044_;
 wire _074_;
 wire _075_;
 wire _076_;
 wire _077_;
 wire _078_;
 wire _079_;
 wire _080_;
 wire _081_;
 wire _082_;
 wire _083_;
 wire _084_;
 wire _085_;
 wire _086_;
 wire _087_;
 wire _088_;
 wire _089_;
 wire _090_;
 wire _091_;
 wire _092_;
 wire _093_;
 wire _094_;
 wire _095_;
 wire _096_;
 wire _097_;
 wire _098_;
 wire _099_;
 wire _100_;
 wire _101_;
 wire _102_;
 wire _103_;
 wire _104_;
 wire _105_;
 wire _106_;
 wire _107_;
 wire _108_;
 wire _109_;
 wire _110_;
 wire _111_;
 wire _112_;
 wire _113_;
 wire _114_;
 wire _115_;
 wire _116_;
 wire _117_;
 wire _118_;
 wire _119_;
 wire _120_;
 wire _127_;
 wire _128_;
 wire _129_;
 wire _130_;
 wire _131_;
 wire _132_;
 wire _133_;
 wire _134_;
 wire _135_;
 wire _136_;
 wire _137_;
 wire _138_;
 wire _139_;
 wire _140_;
 wire _141_;
 wire _142_;
 wire _143_;
 wire _144_;
 wire _145_;
 wire _146_;
 wire _147_;
 wire _148_;
 wire _149_;
 wire _150_;
 wire _151_;
 wire net1;
 wire net2;
 wire net3;
 wire net4;
 wire net5;
 wire net6;
 wire net7;
 wire net8;
 wire done_q;
 wire miso_q;
 wire net9;
 wire mosi_q;
 wire net10;
 wire net11;
 wire sck_old_q;
 wire sck_q;
 wire net12;
 wire ss_q;
 wire [2:0] bit_ct_q;
 wire [7:0] data_q;
 wire [7:0] dout_q;

 INV_X1 _187_ (.A(miso_q),
    .ZN(_091_));
 INV_X1 _188_ (.A(sck_q),
    .ZN(_092_));
 INV_X1 _189_ (.A(sck_old_q),
    .ZN(_093_));
 INV_X1 _190_ (.A(ss_q),
    .ZN(_094_));
 INV_X1 _191_ (.A(net10),
    .ZN(_095_));
 NOR2_X1 _192_ (.A1(ss_q),
    .A2(net10),
    .ZN(_096_));
 AND3_X1 _193_ (.A1(bit_ct_q[2]),
    .A2(bit_ct_q[1]),
    .A3(bit_ct_q[0]),
    .ZN(_097_));
 NOR2_X1 _194_ (.A1(_092_),
    .A2(sck_old_q),
    .ZN(_098_));
 AND3_X1 _195_ (.A1(_096_),
    .A2(_097_),
    .A3(_098_),
    .ZN(_024_));
 AOI21_X1 _196_ (.A(ss_q),
    .B1(_093_),
    .B2(sck_q),
    .ZN(_099_));
 OAI21_X1 _197_ (.A(_094_),
    .B1(sck_old_q),
    .B2(_092_),
    .ZN(_100_));
 NOR2_X1 _198_ (.A1(ss_q),
    .A2(_097_),
    .ZN(_101_));
 MUX2_X1 _199_ (.A(net1),
    .B(mosi_q),
    .S(_101_),
    .Z(_102_));
 MUX2_X1 _200_ (.A(data_q[0]),
    .B(_102_),
    .S(_100_),
    .Z(_025_));
 MUX2_X1 _201_ (.A(net2),
    .B(data_q[0]),
    .S(_101_),
    .Z(_103_));
 MUX2_X1 _202_ (.A(data_q[1]),
    .B(_103_),
    .S(_100_),
    .Z(_026_));
 MUX2_X1 _203_ (.A(net3),
    .B(data_q[1]),
    .S(_101_),
    .Z(_104_));
 MUX2_X1 _204_ (.A(data_q[2]),
    .B(_104_),
    .S(_100_),
    .Z(_027_));
 MUX2_X1 _205_ (.A(net4),
    .B(data_q[2]),
    .S(_101_),
    .Z(_105_));
 MUX2_X1 _206_ (.A(data_q[3]),
    .B(_105_),
    .S(_100_),
    .Z(_028_));
 MUX2_X1 _207_ (.A(net5),
    .B(data_q[3]),
    .S(_101_),
    .Z(_106_));
 MUX2_X1 _208_ (.A(data_q[4]),
    .B(_106_),
    .S(_100_),
    .Z(_029_));
 MUX2_X1 _209_ (.A(net6),
    .B(data_q[4]),
    .S(_101_),
    .Z(_107_));
 MUX2_X1 _210_ (.A(data_q[5]),
    .B(_107_),
    .S(_100_),
    .Z(_030_));
 MUX2_X1 _211_ (.A(net7),
    .B(data_q[5]),
    .S(_101_),
    .Z(_108_));
 MUX2_X1 _212_ (.A(data_q[6]),
    .B(_108_),
    .S(_100_),
    .Z(_031_));
 MUX2_X1 _213_ (.A(net8),
    .B(data_q[6]),
    .S(_101_),
    .Z(_109_));
 MUX2_X1 _214_ (.A(data_q[7]),
    .B(_109_),
    .S(_100_),
    .Z(_032_));
 MUX2_X1 _215_ (.A(bit_ct_q[0]),
    .B(_138_),
    .S(_098_),
    .Z(_110_));
 AND2_X1 _216_ (.A1(_096_),
    .A2(_110_),
    .ZN(_033_));
 AND3_X1 _217_ (.A1(bit_ct_q[0]),
    .A2(sck_q),
    .A3(_093_),
    .ZN(_111_));
 NAND4_X1 _218_ (.A1(bit_ct_q[1]),
    .A2(bit_ct_q[0]),
    .A3(sck_q),
    .A4(_093_),
    .ZN(_112_));
 OAI21_X1 _219_ (.A(_096_),
    .B1(_111_),
    .B2(bit_ct_q[1]),
    .ZN(_113_));
 AOI21_X1 _220_ (.A(_113_),
    .B1(_111_),
    .B2(bit_ct_q[1]),
    .ZN(_034_));
 XNOR2_X1 _221_ (.A(bit_ct_q[2]),
    .B(_112_),
    .ZN(_114_));
 AND2_X1 _222_ (.A1(_096_),
    .A2(_114_),
    .ZN(_035_));
 AND4_X1 _223_ (.A1(sck_q),
    .A2(_093_),
    .A3(_150_),
    .A4(_097_),
    .ZN(_115_));
 NAND4_X1 _224_ (.A1(sck_q),
    .A2(_093_),
    .A3(_150_),
    .A4(_097_),
    .ZN(_116_));
 NAND2_X1 _225_ (.A1(dout_q[0]),
    .A2(_116_),
    .ZN(_117_));
 NAND2_X1 _226_ (.A1(mosi_q),
    .A2(_115_),
    .ZN(_118_));
 AOI21_X1 _227_ (.A(net10),
    .B1(_117_),
    .B2(_118_),
    .ZN(_036_));
 NAND2_X1 _228_ (.A1(dout_q[1]),
    .A2(_116_),
    .ZN(_119_));
 NAND2_X1 _229_ (.A1(data_q[0]),
    .A2(_115_),
    .ZN(_120_));
 AOI21_X1 _230_ (.A(net10),
    .B1(_119_),
    .B2(_120_),
    .ZN(_037_));
 NAND2_X1 _231_ (.A1(dout_q[2]),
    .A2(_116_),
    .ZN(_074_));
 NAND2_X1 _232_ (.A1(data_q[1]),
    .A2(_115_),
    .ZN(_075_));
 AOI21_X1 _233_ (.A(net10),
    .B1(_074_),
    .B2(_075_),
    .ZN(_038_));
 NAND2_X1 _234_ (.A1(dout_q[3]),
    .A2(_116_),
    .ZN(_076_));
 NAND2_X1 _235_ (.A1(data_q[2]),
    .A2(_115_),
    .ZN(_077_));
 AOI21_X1 _236_ (.A(net10),
    .B1(_076_),
    .B2(_077_),
    .ZN(_039_));
 NAND2_X1 _237_ (.A1(dout_q[4]),
    .A2(_116_),
    .ZN(_078_));
 NAND2_X1 _238_ (.A1(data_q[3]),
    .A2(_115_),
    .ZN(_079_));
 AOI21_X1 _239_ (.A(net10),
    .B1(_078_),
    .B2(_079_),
    .ZN(_040_));
 NAND2_X1 _240_ (.A1(dout_q[5]),
    .A2(_116_),
    .ZN(_080_));
 NAND2_X1 _241_ (.A1(data_q[4]),
    .A2(_115_),
    .ZN(_081_));
 AOI21_X1 _242_ (.A(net10),
    .B1(_080_),
    .B2(_081_),
    .ZN(_041_));
 NAND2_X1 _243_ (.A1(dout_q[6]),
    .A2(_116_),
    .ZN(_082_));
 NAND2_X1 _244_ (.A1(data_q[5]),
    .A2(_115_),
    .ZN(_083_));
 AOI21_X1 _245_ (.A(net10),
    .B1(_082_),
    .B2(_083_),
    .ZN(_042_));
 NAND2_X1 _246_ (.A1(dout_q[7]),
    .A2(_116_),
    .ZN(_084_));
 NAND2_X1 _247_ (.A1(data_q[6]),
    .A2(_115_),
    .ZN(_085_));
 AOI21_X1 _248_ (.A(net10),
    .B1(_084_),
    .B2(_085_),
    .ZN(_043_));
 NOR2_X1 _249_ (.A1(sck_q),
    .A2(_093_),
    .ZN(_086_));
 NAND2_X1 _250_ (.A1(_092_),
    .A2(sck_old_q),
    .ZN(_087_));
 NAND3_X1 _251_ (.A1(sck_q),
    .A2(_093_),
    .A3(_150_),
    .ZN(_088_));
 AOI22_X1 _252_ (.A1(_150_),
    .A2(_098_),
    .B1(_099_),
    .B2(_087_),
    .ZN(_089_));
 OAI211_X1 _253_ (.A(data_q[7]),
    .B(_088_),
    .C1(_086_),
    .C2(_100_),
    .ZN(_090_));
 OAI211_X1 _254_ (.A(_095_),
    .B(_090_),
    .C1(_089_),
    .C2(_091_),
    .ZN(_044_));
 DFF_X1 _255_ (.D(_024_),
    .CK(clk),
    .Q(done_q),
    .QN(_148_));
 DFF_X1 _256_ (.D(net9),
    .CK(clk),
    .Q(mosi_q),
    .QN(_149_));
 DFF_X1 _257_ (.D(net12),
    .CK(clk),
    .Q(ss_q),
    .QN(_150_));
 DFF_X1 _258_ (.D(net11),
    .CK(clk),
    .Q(sck_q),
    .QN(_151_));
 DFF_X1 _259_ (.D(sck_q),
    .CK(clk),
    .Q(sck_old_q),
    .QN(_147_));
 DFF_X1 _260_ (.D(_025_),
    .CK(clk),
    .Q(data_q[0]),
    .QN(_146_));
 DFF_X1 _261_ (.D(_026_),
    .CK(clk),
    .Q(data_q[1]),
    .QN(_145_));
 DFF_X1 _262_ (.D(_027_),
    .CK(clk),
    .Q(data_q[2]),
    .QN(_144_));
 DFF_X1 _263_ (.D(_028_),
    .CK(clk),
    .Q(data_q[3]),
    .QN(_143_));
 DFF_X1 _264_ (.D(_029_),
    .CK(clk),
    .Q(data_q[4]),
    .QN(_142_));
 DFF_X1 _265_ (.D(_030_),
    .CK(clk),
    .Q(data_q[5]),
    .QN(_141_));
 DFF_X1 _266_ (.D(_031_),
    .CK(clk),
    .Q(data_q[6]),
    .QN(_140_));
 DFF_X1 _267_ (.D(_032_),
    .CK(clk),
    .Q(data_q[7]),
    .QN(_139_));
 DFF_X1 _268_ (.D(_033_),
    .CK(clk),
    .Q(bit_ct_q[0]),
    .QN(_138_));
 DFF_X1 _269_ (.D(_034_),
    .CK(clk),
    .Q(bit_ct_q[1]),
    .QN(_137_));
 DFF_X1 _270_ (.D(_035_),
    .CK(clk),
    .Q(bit_ct_q[2]),
    .QN(_136_));
 DFF_X1 _271_ (.D(_036_),
    .CK(clk),
    .Q(dout_q[0]),
    .QN(_135_));
 DFF_X1 _272_ (.D(_037_),
    .CK(clk),
    .Q(dout_q[1]),
    .QN(_134_));
 DFF_X1 _273_ (.D(_038_),
    .CK(clk),
    .Q(dout_q[2]),
    .QN(_133_));
 DFF_X1 _274_ (.D(_039_),
    .CK(clk),
    .Q(dout_q[3]),
    .QN(_132_));
 DFF_X1 _275_ (.D(_040_),
    .CK(clk),
    .Q(dout_q[4]),
    .QN(_131_));
 DFF_X1 _276_ (.D(_041_),
    .CK(clk),
    .Q(dout_q[5]),
    .QN(_130_));
 DFF_X1 _277_ (.D(_042_),
    .CK(clk),
    .Q(dout_q[6]),
    .QN(_129_));
 DFF_X1 _278_ (.D(_043_),
    .CK(clk),
    .Q(dout_q[7]),
    .QN(_128_));
 DFF_X1 _279_ (.D(_044_),
    .CK(clk),
    .Q(miso_q),
    .QN(_127_));
 BUF_X1 input1 (.A(din[0]),
    .Z(net1));
 BUF_X1 input10 (.A(rst),
    .Z(net10));
 BUF_X1 input11 (.A(sck),
    .Z(net11));
 BUF_X1 input12 (.A(ss),
    .Z(net12));
 BUF_X1 input2 (.A(din[1]),
    .Z(net2));
 BUF_X1 input3 (.A(din[2]),
    .Z(net3));
 BUF_X1 input4 (.A(din[3]),
    .Z(net4));
 BUF_X1 input5 (.A(din[4]),
    .Z(net5));
 BUF_X1 input6 (.A(din[5]),
    .Z(net6));
 BUF_X1 input7 (.A(din[6]),
    .Z(net7));
 BUF_X1 input8 (.A(din[7]),
    .Z(net8));
 BUF_X1 input9 (.A(mosi),
    .Z(net9));
 assign done = done_q;
 assign dout[0] = dout_q[0];
 assign dout[1] = dout_q[1];
 assign dout[2] = dout_q[2];
 assign dout[3] = dout_q[3];
 assign dout[4] = dout_q[4];
 assign dout[5] = dout_q[5];
 assign dout[6] = dout_q[6];
 assign dout[7] = dout_q[7];
 assign miso = miso_q;
endmodule
