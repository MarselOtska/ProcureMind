using pm from '../db/schema';
@path:'/procurement'
service Procurement {
 @readonly entity Orders as projection on pm.Orders;
 @readonly entity Receipts as projection on pm.Receipts;
}
