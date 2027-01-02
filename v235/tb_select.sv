module tb;
 reg [11:0] ions;
 wire valid;
 ion_select235 dut(ions,valid);
 integer n,i,count,ones,pairs,rejected;
 reg collision,expected;
 initial begin
  ones=0;pairs=0;rejected=0;
  for(n=0;n<4096;n=n+1)begin
   ions=n;#1;count=0;collision=0;
   for(i=0;i<12;i=i+1)if(ions[i])count=count+1;
   for(i=0;i<6;i=i+1)if(ions[i]&&ions[i+6])collision=1;
   expected=(count==1||count==2)&&!collision;
   if(valid!==expected)$fatal(1,"mask %h",ions);
   if(valid)begin if(count==1)ones=ones+1;else pairs=pairs+1;end
   else rejected=rejected+1;
  end
  if(ones!=12||pairs!=60||rejected!=4024)$fatal(1,"unexpected coverage");
  $display("PASS ALL 4096 SELECT MASKS: %0d singles %0d pairs %0d rejected",ones,pairs,rejected);
  $finish;
 end
endmodule
